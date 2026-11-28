from typing import Optional
from urllib.parse import urlsplit

import cloudinary.uploader
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.User.Controller.PostController.delete_media_storage_controller import (
    clean_up_media_storage,
)
from src.User.model import (
    BlockList,
    PostChoiceMetadataModel,
    PostModel,
    UserModel,
)

ANSWER_KEYS = {
    "main_focus",
    "current_feeling",
    "my_interest",
    "biggest_wish",
}
MAX_IMAGE_SIZE = 10 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/gif",
    "image/webp",
}


def _normalize_choice(response_key: str, option_id: str) -> tuple[str, str]:
    normalized_key = response_key.strip().lower()
    normalized_option = option_id.strip().upper()
    if normalized_key not in ANSWER_KEYS or not normalized_option:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide a valid response_key and option_id.",
        )
    return normalized_key, normalized_option


def _validate_link(link_url: Optional[str]) -> Optional[str]:
    normalized_link = link_url.strip() if link_url else None
    if normalized_link:
        parsed_link = urlsplit(normalized_link)
        if parsed_link.scheme not in {"http", "https"} or not parsed_link.netloc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="link_url must be a valid HTTP or HTTPS URL.",
            )
    return normalized_link


def get_choice_posts_controller(
    response_key: str,
    option_id: str,
    current_user_id: int,
    db: Session,
    limit: int,
    offset: int,
) -> list[dict]:
    normalized_key, normalized_option = _normalize_choice(response_key, option_id)
    user_choice = getattr(UserModel, normalized_key)
    current_user = (
        db.query(UserModel)
        .filter(UserModel.id == current_user_id)
        .first()
    )
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )
    if (getattr(current_user, normalized_key) or "").strip().upper() != normalized_option:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view posts for an option you selected.",
        )

    posts = (
        db.query(PostModel, UserModel, PostChoiceMetadataModel)
        .join(PostChoiceMetadataModel, PostChoiceMetadataModel.post_id == PostModel.id)
        .join(UserModel, UserModel.id == PostModel.author_id)
        .filter(
            PostChoiceMetadataModel.response_key == normalized_key,
            PostChoiceMetadataModel.option_id == normalized_option,
            func.upper(func.trim(user_choice)) == normalized_option,
            PostModel.is_deleted == False,
            PostModel.moderation_status == "approved",
            ~db.query(BlockList.id)
            .filter(
                BlockList.blocker_id == current_user_id,
                BlockList.blocked_id == PostModel.author_id,
            )
            .exists(),
            ~db.query(BlockList.id)
            .filter(
                BlockList.blocked_id == current_user_id,
                BlockList.blocker_id == PostModel.author_id,
            )
            .exists(),
        )
        .order_by(PostModel.created_at.desc(), PostModel.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return [
        {
            "id": post.id,
            "text_content": post.text_content,
            "media_url": post.media_url,
            "media_type": post.media_type,
            "thumbnail_url": post.thumbnail_url,
            "link_url": metadata.link_url,
            "response_key": metadata.response_key,
            "option_id": metadata.option_id,
            "created_at": post.created_at,
            "author": {
                "id": author.id,
                "firstname": author.firstname,
                "lastname": author.lastname,
                "profile_image_url": author.profile_image_url,
            },
        }
        for post, author, metadata in posts
    ]


def get_my_post_by_choice_controller(
    response_key: str,
    option_id: str,
    current_user_id: int,
    db: Session,
) -> dict:
    normalized_key, normalized_option = _normalize_choice(response_key, option_id)
    result = (
        db.query(PostModel, PostChoiceMetadataModel)
        .join(PostChoiceMetadataModel, PostChoiceMetadataModel.post_id == PostModel.id)
        .filter(
            PostModel.author_id == current_user_id,
            PostModel.is_deleted == False,
            PostChoiceMetadataModel.response_key == normalized_key,
            PostChoiceMetadataModel.option_id == normalized_option,
        )
        .order_by(PostModel.created_at.desc(), PostModel.id.desc())
        .first()
    )
    if result is None:
        return {"post_id": None}

    post, metadata = result
    return {
        "post": {
            "post_id": post.id,
            "text_content": post.text_content,
            "media_url": post.media_url,
            "media_type": post.media_type,
            "thumbnail_url": post.thumbnail_url,
            "created_at": post.created_at,
            "choice_metadata": {
                "response_key": metadata.response_key,
                "option_id": metadata.option_id,
                "link_url": metadata.link_url,
            },
        }
    }


def edit_post_controller(
    post_id: int,
    current_user_id: int,
    db: Session,
    text_content: Optional[str] = None,
    link_url: Optional[str] = None,
    file: Optional[UploadFile] = None,
) -> tuple[PostModel, Optional[str], Optional[str]]:
    if text_content is None and link_url is None and file is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one post field to update.",
        )

    post = (
        db.query(PostModel)
        .filter(
            PostModel.id == post_id,
            PostModel.author_id == current_user_id,
            PostModel.is_deleted == False,
        )
        .with_for_update()
        .first()
    )
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        )

    normalized_link = _validate_link(link_url) if link_url is not None else None
    old_media_url = None
    old_thumbnail_url = None
    if text_content is not None:
        post.text_content = text_content or None

    if file is not None and file.filename:
        content_type = (file.content_type or "").lower()
        if content_type not in ALLOWED_IMAGE_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Post attachments must be a JPEG, PNG, GIF, or WebP image.",
            )

        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)
        if file_size > MAX_IMAGE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Image files must be under 10MB.",
            )

        try:
            upload_result = cloudinary.uploader.upload(
                file.file,
                folder=f"user_posts/user_{current_user_id}/images",
                resource_type="image",
            )
            replacement_url = upload_result.get("secure_url")
            if not replacement_url:
                raise RuntimeError("Cloudinary did not return a secure media URL.")
        except Exception as upload_error:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Post image upload failed: {upload_error}",
            ) from upload_error

        old_media_url = post.media_url
        old_thumbnail_url = post.thumbnail_url
        post.media_url = replacement_url
        post.media_type = "gif" if content_type == "image/gif" else "image"
        post.thumbnail_url = None

    try:
        if post.choice_metadata is None:
            post.choice_metadata = PostChoiceMetadataModel()
        if link_url is not None:
            post.choice_metadata.link_url = normalized_link
        db.commit()
        db.refresh(post)
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update post.",
        ) from None

    return post, old_media_url, old_thumbnail_url


def schedule_replaced_media_cleanup(
    background_tasks,
    media_url: Optional[str],
    thumbnail_url: Optional[str],
) -> None:
    if media_url:
        background_tasks.add_task(
            clean_up_media_storage,
            media_url,
            thumbnail_url,
        )

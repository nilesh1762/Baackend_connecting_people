from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from src.User.Controller.PostController.onboarding_post_controller import (
    edit_post_controller,
    get_choice_posts_controller,
    schedule_replaced_media_cleanup,
)
from src.utils.db import init_db
from src.utils.security import get_current_user_id

user_router = APIRouter(prefix="/user", tags=["Choice Posts"])


@user_router.get("/matches/{response_key}/{option_id}/posts")
def get_posts_for_matching_choice(
    response_key: str,
    option_id: str,
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(init_db),
):
    return get_choice_posts_controller(
        response_key=response_key,
        option_id=option_id,
        current_user_id=current_user_id,
        db=db,
        limit=limit,
        offset=offset,
    )


@user_router.patch(
    "/post/summary/{post_id}",
    status_code=status.HTTP_200_OK,
)
def edit_user_post(
    post_id: int,
    background_tasks: BackgroundTasks,
    text_content: Optional[str] = Form(None),
    link_url: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(init_db),
):
    post, old_media_url, old_thumbnail_url = edit_post_controller(
        post_id=post_id,
        current_user_id=current_user_id,
        db=db,
        text_content=text_content,
        link_url=link_url,
        file=file,
    )
    schedule_replaced_media_cleanup(
        background_tasks,
        old_media_url,
        old_thumbnail_url,
    )
    return {
        "id": post.id,
        "text_content": post.text_content,
        "media_url": post.media_url,
        "media_type": post.media_type,
        "thumbnail_url": post.thumbnail_url,
        "link_url": post.link_url,
        "response_key": post.response_key,
        "option_id": post.option_id,
        "created_at": post.created_at,
        "user_id": post.user_id,
    }

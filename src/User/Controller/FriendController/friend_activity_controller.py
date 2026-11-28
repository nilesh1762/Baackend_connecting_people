import logging

from fastapi import HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.User.model import FriendActivityModel, FriendRequest, RequestStatus, UserModel

logger = logging.getLogger(__name__)


def record_friend_activity(
    db: Session,
    recipient_id: int,
    actor_id: int,
    event_type: str,
    friend_request_id: int | None = None,
) -> None:
    db.add(
        FriendActivityModel(
            recipient_id=recipient_id,
            actor_id=actor_id,
            friend_request_id=friend_request_id,
            event_type=event_type,
        )
    )


def get_friend_activity_controller(
    current_user_id: int,
    db: Session,
    limit: int,
    offset: int,
) -> dict:
    activities = (
        db.query(FriendActivityModel, UserModel)
        .join(UserModel, UserModel.id == FriendActivityModel.actor_id)
        .filter(FriendActivityModel.recipient_id == current_user_id)
        .order_by(
            FriendActivityModel.created_at.desc(),
            FriendActivityModel.id.desc(),
        )
        .offset(offset)
        .limit(limit + 1)
        .all()
    )
    has_more = len(activities) > limit
    page = activities[:limit]
    return {
        "activities": [
            {
                "id": activity.id,
                "event_type": activity.event_type,
                "actor_id": actor.id,
                "actor_name": f"{actor.firstname} {actor.lastname}",
                "actor_avatar": actor.profile_image_url,
                "friend_request_id": activity.friend_request_id,
                "created_at": activity.created_at,
            }
            for activity, actor in page
        ],
        "has_more": has_more,
        "next_offset": offset + len(page),
    }


def withdraw_friend_request_controller(
    request_id: int,
    current_user_id: int,
    db: Session,
) -> dict:
    request = (
        db.query(FriendRequest)
        .filter(
            FriendRequest.id == request_id,
            FriendRequest.sender_id == current_user_id,
            FriendRequest.status == RequestStatus.PENDING,
        )
        .with_for_update()
        .first()
    )
    if request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pending friend request not found.",
        )

    request.status = RequestStatus.DELETED
    record_friend_activity(
        db=db,
        recipient_id=request.receiver_id,
        actor_id=current_user_id,
        event_type="request_withdrawn",
        friend_request_id=request.id,
    )
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Failed to withdraw friend request_id=%s", request_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to withdraw friend request.",
        ) from None

    return {"message": "Friend request withdrawn successfully."}

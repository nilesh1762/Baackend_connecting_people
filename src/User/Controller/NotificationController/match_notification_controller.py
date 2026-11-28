import logging

from fastapi import HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.User.model import UserMatchNotificationModel, UserModel

logger = logging.getLogger(__name__)


def get_match_notifications_controller(
    current_user_id: int,
    db: Session,
    limit: int,
    offset: int,
) -> list[dict]:
    notifications = (
        db.query(UserMatchNotificationModel, UserModel)
        .join(UserModel, UserModel.id == UserMatchNotificationModel.actor_id)
        .filter(UserMatchNotificationModel.recipient_id == current_user_id)
        .order_by(
            UserMatchNotificationModel.created_at.desc(),
            UserMatchNotificationModel.id.desc(),
        )
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [
        {
            "id": notification.id,
            "actor_id": actor.id,
            "actor_name": f"{actor.firstname} {actor.lastname}",
            "actor_avatar": actor.profile_image_url,
            "response_key": notification.response_key,
            "option_id": notification.option_id,
            "is_read": notification.is_read,
            "created_at": notification.created_at,
        }
        for notification, actor in notifications
    ]


def mark_match_notification_read_controller(
    notification_id: int,
    current_user_id: int,
    db: Session,
) -> dict:
    notification = (
        db.query(UserMatchNotificationModel)
        .filter(
            UserMatchNotificationModel.id == notification_id,
            UserMatchNotificationModel.recipient_id == current_user_id,
        )
        .first()
    )
    if notification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )

    notification.is_read = True
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.exception(
            "Failed to mark match notification %s as read",
            notification_id,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update notification.",
        ) from None

    return {"id": notification.id, "is_read": notification.is_read}

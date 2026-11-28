from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.User.Controller.NotificationController.match_notification_controller import (
    get_match_notifications_controller,
    mark_match_notification_read_controller,
)
from src.utils.db import init_db
from src.utils.security import get_current_user_id

user_router = APIRouter(prefix="/user", tags=["Notifications"])


@user_router.get("/match-notifications")
def get_match_notifications(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(init_db),
):
    return get_match_notifications_controller(
        current_user_id=current_user_id,
        db=db,
        limit=limit,
        offset=offset,
    )


@user_router.patch("/match-notifications/{notification_id}/read")
def mark_match_notification_read(
    notification_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(init_db),
):
    return mark_match_notification_read_controller(
        notification_id=notification_id,
        current_user_id=current_user_id,
        db=db,
    )

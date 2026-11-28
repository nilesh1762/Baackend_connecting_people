from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from src.User.Controller.FriendController.friend_activity_controller import (
    get_friend_activity_controller,
    withdraw_friend_request_controller,
)
from src.utils.db import init_db
from src.utils.security import get_current_user_id

user_router = APIRouter(prefix="/user", tags=["Friend Activity"])


@user_router.get("/friend-activity", status_code=status.HTTP_200_OK)
def get_friend_activity(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(init_db),
):
    return get_friend_activity_controller(
        current_user_id=current_user_id,
        db=db,
        limit=limit,
        offset=offset,
    )


@user_router.delete(
    "/friends/request/{request_id}",
    status_code=status.HTTP_200_OK,
)
def withdraw_friend_request(
    request_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(init_db),
):
    return withdraw_friend_request_controller(
        request_id=request_id,
        current_user_id=current_user_id,
        db=db,
    )

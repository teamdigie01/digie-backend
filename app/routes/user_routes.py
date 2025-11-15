from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.schemas.user_schema import UserResponse, UserCreate, UserUpdate
from app.services.user_service import UserService
from app.db.session import get_db
from app.models.user_model import StatusEnum, User
from app.utils.auth_util import require_permissions

router = APIRouter(
    prefix="/user",
    tags=["User Management"],
)


# ---------- GET ALL USERS ----------
@router.get(
    "/",
    response_model=List[UserResponse],
    status_code=status.HTTP_200_OK,
)
def get_all_users_route(
    offset: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("user:read")),
):
    """Retrieve all users with pagination."""
    service = UserService(db=db, current_user=current_user)
    return service.get_all_users(offset=offset, limit=limit)


# ---------- GET USER BY ID ----------
@router.get(
    "/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
)
def get_user_by_id_route(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends((require_permissions("user:read"))),
):
    """Retrieve a user by ID."""
    service = UserService(db=db, current_user=current_user)
    user = service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# ---------- CREATE USER ----------
@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user_route(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends((require_permissions("user:create"))),
):
    """Create a new user with auto-generated password."""
    service = UserService(db=db, current_user=current_user)
    return service.create_user(user_data)


# ---------- UPDATE USER ----------
@router.put(
    "/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
)
def update_user_route(
    user_id: UUID,
    updates: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends((require_permissions("user:update"))),
):
    """Update an existing user. Role/tenant updates restricted by current_user."""
    service = UserService(db=db, current_user=current_user)
    try:
        updated_user = service.update_user(user_id=user_id, updates=updates)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found")
    return updated_user


# ---------- SOFT DELETE USER ----------
@router.delete(
    "/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
)
def soft_delete_user_route(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends((require_permissions("user:delete"))),
):
    """Soft-delete a user by setting their status to INACTIVE."""
    service = UserService(db=db, current_user=current_user)
    try:
        deleted_user = service.soft_delete_user(
            user_id=user_id, status=StatusEnum.INACTIVE
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

    if not deleted_user:
        raise HTTPException(status_code=404, detail="User not found")
    return deleted_user


# ---------- CHNAGE TENANT USER STATUS ----------
@router.put(
    "/{user_id}/{status}",
    status_code=status.HTTP_200_OK,
)
def change_user_status_route(
    user_id: UUID,
    status: StatusEnum,
    db: Session = Depends(get_db),
    current_user: User = Depends((require_permissions("user:update"))),
):
    """Change tenant user status"""
    print("in")
    service = UserService(db=db, current_user=current_user)
    try:
        deleted_user = service.change_user_status(user_id=user_id, status=status)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

    if not deleted_user:
        raise HTTPException(status_code=404, detail="User not found")
    return deleted_user

from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.schemas.permission_schema import (
    PermissionResponse,
    PermissionCreate,
    PermissionUpdate,
)
from app.schemas.common_schema import ActionResponse
from app.services.permission_service import PermissionService
from app.db.session import get_db
from app.models.user_model import User
from app.utils.auth_util import require_permissions

router = APIRouter(
    prefix="/permission",
    tags=["Permission Management"],
)


# ---------- GET ALL PERMISSIONS ----------
@router.get(
    "/",
    response_model=List[PermissionResponse],
    status_code=status.HTTP_200_OK,
)
def get_all_permissions_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("permission:read")),
):
    """Retrieve all permissions."""
    service = PermissionService(db=db)
    return service.get_all_permissions()


# ---------- GET PERMISSION BY ID ----------
@router.get(
    "/{permission_id}",
    response_model=PermissionResponse,
    status_code=status.HTTP_200_OK,
)
def get_permission_by_id_route(
    permission_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("permission:read")),
):
    """Retrieve a permission by ID."""
    service = PermissionService(db=db)
    return service.get_permission_by_id(permission_id)


# ---------- CREATE PERMISSION ----------
@router.post("/", status_code=status.HTTP_201_CREATED, response_model=ActionResponse)
def create_permission_route(
    permission_data: PermissionCreate,
    assign_all: bool = False, 
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("permission:create")),
):
    """Create a new permission. Set assign_all=True to automatically assign it to all roles."""
    service = PermissionService(db=db)

    if assign_all:
        return service.create_permission_and_assign_all_roles(permission_data)

    return service.create_permission(permission_data)


# ---------- UPDATE PERMISSION ----------
@router.put(
    "/{permission_id}", status_code=status.HTTP_200_OK, response_model=ActionResponse
)
def update_permission_route(
    permission_id: UUID,
    updates: PermissionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("permission:update")),
):
    """Update an existing permission."""
    service = PermissionService(db=db)
    return service.update_permission(permission_id, updates)


# ---------- DELETE PERMISSION ----------
@router.delete(
    "/{permission_id}", status_code=status.HTTP_200_OK, response_model=ActionResponse
)
def delete_permission_route(
    permission_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("permission:delete")),
):
    """Delete a permission."""
    service = PermissionService(db=db)
    return service.delete_permission(permission_id)

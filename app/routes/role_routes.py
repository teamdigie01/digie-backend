from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.schemas.role_schema import (
    RoleResponse,
    RoleCreate,
    RoleUpdate
)
from app.schemas.common_schema import ActionResponse
from app.services.role_service import RoleService
from app.db.session import get_db
from app.models.user_model import User
from app.utils.auth_util import require_permissions

router = APIRouter(
    prefix="/role",
    tags=["Role Management"],
)


# ---------- GET ALL ROLES ----------
@router.get(
    "/",
    response_model=List[RoleResponse],
    status_code=status.HTTP_200_OK,
)
def get_all_roles_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("role:read")),
):
    """Retrieve all roles."""
    service = RoleService(db=db)
    return service.get_all_roles()

# ---------- GET TENANT LEVEL ROLES ----------
@router.get(
    "/tenant/roles",
    status_code=status.HTTP_200_OK,
)
def get_all_roles_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("role:read")),
):
    """Retrieve all roles."""
    service = RoleService(db=db)
    return service.get_tenant_level_roles()


# ---------- GET ROLE BY ID ----------
@router.get(
    "/{role_id}",
    response_model=RoleResponse,
    status_code=status.HTTP_200_OK,
)
def get_role_by_id_route(
    role_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("role:read")),
):
    """Retrieve a role by ID."""
    service = RoleService(db=db)
    role = service.get_role_by_id(role_id)
    return role


# ---------- CREATE ROLE ----------
@router.post(
    "/",
    response_model=ActionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_role_route(
    role_data: RoleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("role:create")),
):
    """Create a new role with optional permissions."""
    service = RoleService(db=db)
    return service.create_role(role_data)


# ---------- UPDATE ROLE ----------
@router.put(
    "/{role_id}",
    response_model=ActionResponse,
    status_code=status.HTTP_200_OK,
)
def update_role_route(
    role_id: UUID,
    updates: RoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("role:update")),
):
    """Update a role and its permissions."""
    service = RoleService(db=db)
    return service.update_role(role_id, updates)


# ---------- DELETE ROLE ----------
@router.delete(
    "/{role_id}",
    response_model=ActionResponse,
    status_code=status.HTTP_200_OK,
)
def delete_role_route(
    role_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("role:delete")),
):
    """Delete a role."""
    service = RoleService(db=db)
    return service.delete_role(role_id)

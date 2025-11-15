from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from app.schemas.tenant_schema import (
    TenantResponse,
    TenantCreate,
    TenantUpdate,
    UserResponse,
)
from app.schemas.common_schema import ActionResponse
from app.services.tenant_service import TenantService
from app.db.session import get_db
from app.models.user_model import User
from app.utils.auth_util import require_permissions

router = APIRouter(
    prefix="/tenant",
    tags=["Tenants"],
)


# ---------- GET ALL TENANTS ----------
@router.get("/", response_model=List[TenantResponse], status_code=status.HTTP_200_OK)
def get_all_tenants_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:read")),
):
    service = TenantService(db=db)
    return service.get_all_tenants()


# ---------- GET TENANT BY ID ----------
@router.get(
    "/{tenant_id}", response_model=TenantResponse, status_code=status.HTTP_200_OK
)
def get_tenant_by_id_route(
    tenant_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:read")),
):
    service = TenantService(db=db)
    return service.get_tenant_by_id(tenant_id)


# ---------- CREATE TENANT ----------
@router.post("/", response_model=ActionResponse, status_code=status.HTTP_201_CREATED)
def create_tenant_route(
    tenant_data: TenantCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:create")),
):
    service = TenantService(db=db)
    return service.create_tenant(tenant_data)


# ---------- UPDATE TENANT ----------
@router.put(
    "/{tenant_id}", response_model=ActionResponse, status_code=status.HTTP_200_OK
)
def update_tenant_route(
    tenant_id: UUID,
    updates: TenantUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:update")),
):
    service = TenantService(db=db)
    return service.update_tenant(tenant_id, updates)


# ---------- DELETE TENANT ----------
@router.delete(
    "/{tenant_id}", response_model=ActionResponse, status_code=status.HTTP_200_OK
)
def delete_tenant_route(
    tenant_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:delete")),
):
    service = TenantService(db=db)
    return service.delete_tenant(tenant_id)


# ---------- GET AGENTS FOR TENANT ----------
@router.get(
    "/agents/tenant",
    response_model=List[UserResponse],
    status_code=status.HTTP_200_OK,
)
def get_tenant_agents_route(
    assigned_to_hub: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:read")),
):
    """
    Get agents for the current user's tenant.
    - assigned_to_hub=True → agents assigned to a hub
    - assigned_to_hub=False → agents not assigned to any hub
    - assigned_to_hub=None → all agents
    """
    service = TenantService(db=db)
    return service.get_tenant_agents(
        tenant_id=current_user.tenant_id, assigned_to_hub=assigned_to_hub
    )


# ---------- GET STAFF FOR TENANT ----------
@router.get(
    "/staff/tenant",
    status_code=status.HTTP_200_OK,
)
def get_tenant_staff_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:read")),
):
    service = TenantService(db=db)
    return service.get_tenant_staff(tenant_id=current_user.tenant_id)

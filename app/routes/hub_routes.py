from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.db.session import get_db
from app.models.user_model import User
from app.schemas.hub_schema import HubResponse, HubCreate, HubUpdate
from app.schemas.user_schema import UserResponse
from app.schemas.common_schema import ActionResponse
from app.services.hub_service import HubService
from app.utils.auth_util import require_permissions

router = APIRouter(
    prefix="/hub",
    tags=["Hub Management"],
)


# ---------- GET ALL HUBS ----------
@router.get(
    "/",
    status_code=status.HTTP_200_OK,
)
def get_all_hubs_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("hub:read")),
):
    """Retrieve all hubs for the current user's tenant."""
    service = HubService(db=db)
    return service.get_all_hubs(tenant_id=current_user.tenant_id)


# ---------- GET HUB BY ID ----------
@router.get(
    "/{hub_id}",
    status_code=status.HTTP_200_OK,
)
def get_hub_by_id_route(
    hub_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("hub:read")),
):
    """Retrieve a hub by ID for the current user's tenant."""
    service = HubService(db=db)
    return service.get_hub_by_id(hub_id, tenant_id=current_user.tenant_id)


# ---------- CREATE HUB ----------
@router.post(
    "/",
    response_model=ActionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_hub_route(
    hub_data: HubCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("hub:create")),
):
    """Create a new hub for the current user's tenant."""
    service = HubService(db=db)
    hub_data.tenant_id = current_user.tenant_id
    return service.create_hub(hub_data)


# ---------- UPDATE HUB ----------
@router.put(
    "/{hub_id}",
    response_model=ActionResponse,
    status_code=status.HTTP_200_OK,
)
def update_hub_route(
    hub_id: UUID,
    updates: HubUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("hub:update")),
):
    """Update a hub for the current user's tenant."""
    service = HubService(db=db)
    return service.update_hub(hub_id, tenant_id=current_user.tenant_id, updates=updates)


# ---------- DELETE HUB ----------
@router.delete(
    "/{hub_id}",
    response_model=ActionResponse,
    status_code=status.HTTP_200_OK,
)
def delete_hub_route(
    hub_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("hub:delete")),
):
    """Delete a hub for the current user's tenant."""
    service = HubService(db=db)
    return service.delete_hub(hub_id, tenant_id=current_user.tenant_id)


# ---------- Get Hub agents ----------
@router.get("/{hub_id}/agents")
def get_agents_for_hub(
    hub_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("hub:read")),
):
    service = HubService(db)
    return service.get_hub_agents(hub_id)

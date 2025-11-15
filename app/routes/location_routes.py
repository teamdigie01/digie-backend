from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.schemas.location_schema import (
    LocationResponse,
    LocationCreate,
    LocationUpdate,
)
from app.schemas.common_schema import ActionResponse
from app.services.location_service import LocationService
from app.db.session import get_db
from app.models.user_model import User
from app.utils.auth_util import require_permissions

router = APIRouter(
    prefix="/location",
    tags=["Location Management"],
)


# ---------- GET ALL LOCATIONS ----------
@router.get(
    "/",
    response_model=List[LocationResponse],
    status_code=status.HTTP_200_OK,
)
def get_all_locations(
    offset: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("location:read")),
):
    """Retrieve all locations for the current tenant with pagination."""
    service = LocationService(db=db)
    return service.get_all_locations(
        tenant_id=current_user.tenant_id, offset=offset, limit=limit
    )


# ---------- GET LOCATION BY ID ----------
@router.get(
    "/{location_id}",
    response_model=LocationResponse,
    status_code=status.HTTP_200_OK,
)
def get_location_by_id(
    location_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("location:read")),
):
    """Retrieve a location by ID for the current tenant."""
    service = LocationService(db=db)
    location = service.get_location_by_id(
        location_id=location_id, tenant_id=current_user.tenant_id
    )
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    return location


# ---------- CREATE LOCATION ----------
@router.post(
    "/",
    response_model=ActionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_location(
    location_data: LocationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("location:create")),
):
    """Create a new location for the current tenant."""
    service = LocationService(db=db)
    location = service.create_location(
        location_data=location_data, tenant_id=current_user.tenant_id
    )
    return location


# ---------- UPDATE LOCATION ----------
@router.put(
    "/{location_id}",
    response_model=ActionResponse,
    status_code=status.HTTP_200_OK,
)
def update_location(
    location_id: UUID,
    updates: LocationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("location:update")),
):
    """Update an existing location for the current tenant."""
    service = LocationService(db=db)
    updated_location = service.update_location(
        location_id=location_id, updates=updates, tenant_id=current_user.tenant_id
    )
    if not updated_location:
        raise HTTPException(status_code=404, detail="Location not found")
    return updated_location


# ---------- DELETE LOCATION ----------
@router.delete(
    "/{location_id}",
    response_model=ActionResponse,
    status_code=status.HTTP_200_OK,
)
def delete_location(
    location_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("location:delete")),
):
    """Delete a location for the current tenant."""
    service = LocationService(db=db)
    deleted_location = service.delete_location(
        location_id=location_id, tenant_id=current_user.tenant_id
    )
    if not deleted_location:
        raise HTTPException(status_code=404, detail="Location not found")
    return deleted_location

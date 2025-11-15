from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.schemas.district_schema import DistrictResponse, DistrictCreate, DistrictUpdate
from app.schemas.common_schema import ActionResponse
from app.services.district_service import DistrictService
from app.db.session import get_db
from app.models.user_model import User
from app.utils.auth_util import require_permissions

router = APIRouter(
    prefix="/district",
    tags=["District Management"],
)


# ---------- GET ALL DISTRICTS ----------
@router.get("/", response_model=List[DistrictResponse], status_code=status.HTTP_200_OK)
def get_all_districts(
    offset: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("district:read")),
):
    service = DistrictService(db=db)
    return service.get_all_districts(offset=offset, limit=limit)


# ---------- GET DISTRICT BY ID ----------
@router.get(
    "/{district_id}", response_model=DistrictResponse, status_code=status.HTTP_200_OK
)
def get_district_by_id(
    district_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("district:read")),
):
    service = DistrictService(db=db)
    return service.get_district_by_id(district_id=district_id)


# ---------- CREATE DISTRICT ----------
@router.post("/", response_model=DistrictResponse, status_code=status.HTTP_201_CREATED)
def create_district(
    district_data: DistrictCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("district:create")),
):
    service = DistrictService(db=db)
    return service.create_district(district_data=district_data)


# ---------- UPDATE DISTRICT ----------
@router.put(
    "/{district_id}", response_model=DistrictResponse, status_code=status.HTTP_200_OK
)
def update_district(
    district_id: UUID,
    updates: DistrictUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("district:update")),
):
    service = DistrictService(db=db)
    return service.update_district(district_id=district_id, updates=updates)


# ---------- DELETE DISTRICT ----------
@router.delete("/{district_id}", status_code=status.HTTP_200_OK)
def delete_district(
    district_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("district:delete")),
):
    service = DistrictService(db=db)
    return service.delete_district(district_id=district_id)

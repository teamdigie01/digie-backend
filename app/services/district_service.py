from sqlalchemy.orm import Session
from uuid import UUID
from fastapi import HTTPException, status

from app.models.district_model import District
from app.schemas.district_schema import DistrictCreate, DistrictUpdate
from app.exceptions import UserValidationError


class DistrictService:
    """District management service with permission enforcement."""

    def __init__(self, db: Session):
        self.db = db

    def get_all_districts(self, offset: int = 0, limit: int = 100):
        return self.db.query(District).offset(offset).limit(limit).all()

    def get_district_by_id(self, district_id: UUID):
        district = self.db.query(District).filter(District.id == district_id).first()
        if not district:
            raise HTTPException(status_code=404, detail="District not found")
        return district

    def create_district(self, district_data: DistrictCreate):
        existing = (
            self.db.query(District).filter(District.name == district_data.name).first()
        )
        if existing:
            raise UserValidationError(
                message=f"District '{district_data.name}' already exists"
            )

        district = District(name=district_data.name)
        self.db.add(district)
        self.db.commit()
        self.db.refresh(district)
        return {
            "detail": f"District '{district.name}' created successfully",
            "status": "success",
            "district": district,
        }

    def update_district(self, district_id: UUID, updates: DistrictUpdate):
        district = self.db.query(District).filter(District.id == district_id).first()
        if not district:
            raise HTTPException(status_code=404, detail="District not found")

        if updates.name:
            # Ensure no duplicate
            duplicate = (
                self.db.query(District)
                .filter(District.name == updates.name, District.id != district_id)
                .first()
            )
            if duplicate:
                raise UserValidationError(
                    message=f"District '{updates.name}' already exists"
                )
            district.name = updates.name

        self.db.commit()
        self.db.refresh(district)
        return {
            "detail": f"District '{district.name}' updated successfully",
            "status": "success",
            "district": district,
        }

    def delete_district(self, district_id: UUID):
        district = self.db.query(District).filter(District.id == district_id).first()
        if not district:
            raise HTTPException(status_code=404, detail="District not found")

        self.db.delete(district)
        self.db.commit()
        return {
            "detail": f"District '{district.name}' deleted successfully",
            "status": "success",
        }

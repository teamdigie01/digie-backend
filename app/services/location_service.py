from sqlalchemy.orm import Session, selectinload
from uuid import UUID
from fastapi import HTTPException
from typing import List
from app.models.location_model import Location
from app.models.district_model import District
from app.schemas.location_schema import LocationCreate, LocationUpdate, LocationResponse
from app.exceptions import UserValidationError


class LocationService:
    """Tenant-scoped location management service."""

    def __init__(self, db: Session):
        self.db = db

    # ----------------------------- Mapping -----------------------------
    def map_location(self, location: Location) -> LocationResponse:
        return LocationResponse(
            id=location.id,
            name=location.name,
            tenant_id=location.tenant_id,
            district_id=location.district_id,
            district_name=location.district.name if location.district else None,
            location_lat=location.location_lat,
            location_lang=location.location_lang,
            setting=location.setting,
            description=location.description,
            hubs_count=len(location.hubs) if location.hubs else 0,
            created_at=location.created_at,
            updated_at=location.updated_at,
        )

    # ----------------------------- READ -----------------------------
    def get_all_locations(
        self, tenant_id: UUID, offset: int = 0, limit: int = 100
    ) -> List[LocationResponse]:
        """Fetch all locations belonging to a specific tenant."""
        locations = (
            self.db.query(Location)
            .filter(Location.tenant_id == tenant_id)
            .options(
                selectinload(Location.district),
                selectinload(Location.hubs),
            )
            .offset(offset)
            .limit(limit)
            .all()
        )
        return [self.map_location(loc) for loc in locations]

    def get_location_by_id(
        self, location_id: UUID, tenant_id: UUID
    ) -> LocationResponse:
        """Fetch a single location with related data."""
        location = (
            self.db.query(Location)
            .filter(Location.id == location_id, Location.tenant_id == tenant_id)
            .options(
                selectinload(Location.district),
                selectinload(Location.hubs),
            )
            .first()
        )
        if not location:
            raise HTTPException(status_code=404, detail="Location not found")
        return self.map_location(location)

    # ----------------------------- CREATE -----------------------------
    def create_location(self, location_data: LocationCreate, tenant_id: UUID):
        """Create a new location under the given tenant."""
        # Check for duplicate name within tenant
        if (
            self.db.query(Location)
            .filter(
                Location.name == location_data.name, Location.tenant_id == tenant_id
            )
            .first()
        ):
            raise UserValidationError(
                "Location with this name already exists for this tenant"
            )

        # Validate district existence
        district = (
            self.db.query(District)
            .filter(District.id == location_data.district_id)
            .first()
        )
        if not district:
            raise UserValidationError("Invalid district_id provided")

        location = Location(
            tenant_id=tenant_id,
            name=location_data.name,
            district_id=location_data.district_id,
            location_lat=location_data.location_lat,
            location_lang=location_data.location_lang,
            setting=location_data.setting,
            description=location_data.description,
        )

        self.db.add(location)
        self.db.commit()
        self.db.refresh(location)

        return {
            "detail": f"Location '{location.name}' created successfully",
            "status": "success",
        }

    # ----------------------------- UPDATE -----------------------------
    def update_location(
        self, location_id: UUID, updates: LocationUpdate, tenant_id: UUID
    ):
        """Update location details."""
        location = (
            self.db.query(Location)
            .filter(Location.id == location_id, Location.tenant_id == tenant_id)
            .first()
        )
        if not location:
            raise HTTPException(status_code=404, detail="Location not found")

        # Check for duplicate name
        if updates.name:
            existing = (
                self.db.query(Location)
                .filter(
                    Location.name == updates.name,
                    Location.tenant_id == tenant_id,
                    Location.id != location_id,
                )
                .first()
            )
            if existing:
                raise UserValidationError(
                    "Location with this name already exists for this tenant"
                )
            location.name = updates.name

        # Validate and update district
        if updates.district_id:
            district = (
                self.db.query(District)
                .filter(District.id == updates.district_id)
                .first()
            )
            if not district:
                raise UserValidationError("Invalid district_id provided")
            location.district_id = updates.district_id

        # Apply other fields
        if updates.location_lat is not None:
            location.location_lat = updates.location_lat
        if updates.location_lang is not None:
            location.location_lang = updates.location_lang
        if updates.setting is not None:
            location.setting = updates.setting
        if updates.description is not None:
            location.description = updates.description

        self.db.commit()
        self.db.refresh(location)

        return {
            "detail": f"Location '{location.name}' updated successfully",
            "status": "success",
        }

    # ----------------------------- DELETE -----------------------------
    def delete_location(self, location_id: UUID, tenant_id: UUID):
        """Delete a location if no dependent hubs exist."""
        location = (
            self.db.query(Location)
            .filter(Location.id == location_id, Location.tenant_id == tenant_id)
            .options(selectinload(Location.hubs))
            .first()
        )
        if not location:
            raise HTTPException(status_code=404, detail="Location not found")

        # Prevent deletion if linked hubs exist
        if location.hubs and len(location.hubs) > 0:
            raise UserValidationError(
                f"Cannot delete location '{location.name}' because it has associated hubs."
            )

        self.db.delete(location)
        self.db.commit()

        return {
            "detail": f"Location '{location.name}' deleted successfully",
            "status": "success",
        }

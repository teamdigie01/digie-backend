from sqlalchemy.orm import Session, selectinload
from uuid import UUID
from fastapi import HTTPException
from typing import List

from app.models.hub_model import Hub
from app.models.location_model import Location
from app.schemas.hub_schema import HubCreate, HubUpdate, HubResponse
from app.models.hub_agent import HubAgent
from app.models.user_model import User
from app.schemas.user_schema import UserResponse
from app.exceptions import UserValidationError


class HubService:
    """Hub management service."""

    def __init__(self, db: Session):
        self.db = db

    def get_all_hubs(self, tenant_id: UUID):
        hubs = (
            self.db.query(Hub)
            .options(
                selectinload(Hub.manager),
                selectinload(Hub.location),
                selectinload(Hub.customers),
                selectinload(Hub.hub_products),
                selectinload(Hub.hub_agents),
            )
            .filter(Hub.tenant_id == tenant_id)
            .all()
        )

        return [
            {
                "id": hub.id,
                "hub_name": hub.hub_name,
                "tenant_id": hub.tenant_id,
                "location_id": hub.location_id,
                "manager_id": hub.manager_id,
                "created_at": hub.created_at,
                "updated_at": hub.updated_at,
                "manager": hub.manager,
                "location": hub.location,
                "customers_count": len(hub.customers),
                "hub_products_count": len(hub.hub_products),
                "hub_agents_count": len(hub.hub_agents),
            }
            for hub in hubs
        ]

    def get_hub_by_id(self, hub_id: UUID, tenant_id: UUID):
        hub = (
            self.db.query(Hub)
            .options(
                selectinload(Hub.manager),
                selectinload(Hub.location),
                selectinload(Hub.customers),
                selectinload(Hub.hub_products),
                selectinload(Hub.hub_agents),
            )
            .filter(Hub.id == hub_id, Hub.tenant_id == tenant_id)
            .first()
        )
        if not hub:
            raise HTTPException(status_code=404, detail="Hub not found for this tenant")

        return {
            "id": hub.id,
            "hub_name": hub.hub_name,
            "tenant_id": hub.tenant_id,
            "location_id": hub.location_id,
            "manager_id": hub.manager_id,
            "created_at": hub.created_at,
            "updated_at": hub.updated_at,
            "manager": hub.manager,
            "location": hub.location,
            "customers_count": len(hub.customers),
            "hub_products_count": len(hub.hub_products),
            "hub_agents_count": len(hub.hub_agents),
        }

    def create_hub(self, hub_data: HubCreate):
        """Create a new hub for a tenant."""
        # Check if a hub with the same name already exists for this tenant
        existing = (
            self.db.query(Hub)
            .filter(
                Hub.hub_name == hub_data.hub_name, Hub.tenant_id == hub_data.tenant_id
            )
            .first()
        )
        if existing:
            raise UserValidationError(
                "A hub with that name already exists for this tenant"
            )

        # Validate that location exists and belongs to the same tenant
        location = (
            self.db.query(Location)
            .filter(
                Location.id == hub_data.location_id,
                Location.tenant_id == hub_data.tenant_id,
            )
            .first()
        )
        if not location:
            raise UserValidationError("Invalid location_id provided for this tenant")

        hub = Hub(
            hub_name=hub_data.hub_name,
            tenant_id=hub_data.tenant_id,
            location_id=hub_data.location_id,
            manager_id=hub_data.manager_id,
        )

        self.db.add(hub)
        self.db.commit()
        self.db.refresh(hub)

        return {
            "detail": f"Hub '{hub.hub_name}' created successfully",
            "status": "success",
        }

    def update_hub(self, hub_id: UUID, tenant_id: UUID, updates: HubUpdate):
        """Update an existing hub for a tenant."""
        hub = (
            self.db.query(Hub)
            .filter(Hub.id == hub_id, Hub.tenant_id == tenant_id)
            .first()
        )
        if not hub:
            raise HTTPException(status_code=404, detail="Hub not found for this tenant")

        if updates.hub_name is not None:
            hub.hub_name = updates.hub_name
        if updates.location_id is not None:
            # Validate location exists for the same tenant
            location = (
                self.db.query(Location)
                .filter(
                    Location.id == updates.location_id, Location.tenant_id == tenant_id
                )
                .first()
            )
            if not location:
                raise UserValidationError(
                    "Invalid location_id provided for this tenant"
                )
            hub.location_id = updates.location_id
        if updates.manager_id is not None:
            hub.manager_id = updates.manager_id

        self.db.commit()
        self.db.refresh(hub)

        return {
            "detail": f"Hub '{hub.hub_name}' updated successfully",
            "status": "success",
        }

    def delete_hub(self, hub_id: UUID, tenant_id: UUID):
        """Delete a hub for a tenant."""
        hub = (
            self.db.query(Hub)
            .filter(Hub.id == hub_id, Hub.tenant_id == tenant_id)
            .first()
        )
        if not hub:
            raise HTTPException(status_code=404, detail="Hub not found for this tenant")

        self.db.delete(hub)
        self.db.commit()

        return {
            "detail": f"Hub '{hub.hub_name}' deleted successfully",
            "status": "success",
        }

    def get_hub_agents(self, hub_id: UUID):
        """Retrieve all agents assigned to a specific hub."""
        agents = (
            self.db.query(User)
            .join(HubAgent, HubAgent.agent_id == User.id)
            .filter(HubAgent.hub_id == hub_id)
            .all()
        )

        result = []
        for agent in agents:
            agent_dict = agent.__dict__.copy()
            agent_dict.pop("password", None)
            agent_dict.pop("_sa_instance_state", None)
            result.append(agent_dict)

        return result

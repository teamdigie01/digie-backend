from pydantic import BaseModel
from typing import Optional, List, Any
from uuid import UUID
from datetime import datetime


# -----------------------------
# User (manager) response
# -----------------------------
class UserResponse(BaseModel):
    id: UUID
    first_name: str
    last_name: str
    email: str

    model_config = dict(from_attributes=True)


# -----------------------------
# Location response (matches model)
# -----------------------------
class LocationResponse(BaseModel):
    id: UUID
    name: str  # match your SQLAlchemy field

    model_config = dict(from_attributes=True)


# -----------------------------
# Customer response
# -----------------------------
class CustomerResponse(BaseModel):
    id: UUID
    first_name: str
    last_name: str
    email: Optional[str] = None

    model_config = dict(from_attributes=True)


# -----------------------------
# Hub product response
# -----------------------------
class HubProductResponse(BaseModel):
    id: UUID
    product_name: str
    quantity: Optional[int] = None

    model_config = dict(from_attributes=True)


# -----------------------------
# Hub agent response
# -----------------------------
class HubAgentResponse(BaseModel):
    id: UUID
    agent_name: str
    email: Optional[str] = None

    model_config = dict(from_attributes=True)


# -----------------------------
# Base Hub schema
# -----------------------------
class HubBase(BaseModel):
    hub_name: str
    tenant_id: UUID
    location_id: UUID
    manager_id: Optional[UUID] = None


# -----------------------------
# Hub create schema
# -----------------------------
class HubCreate(HubBase):
    pass


# -----------------------------
# Hub update schema
# -----------------------------
class HubUpdate(BaseModel):
    hub_name: Optional[str] = None
    location_id: Optional[UUID] = None
    manager_id: Optional[UUID] = None


# -----------------------------
# Full Hub response with nested relationships
# -----------------------------
class HubResponse(BaseModel):
    id: UUID
    hub_name: str
    tenant_id: UUID
    location_id: UUID
    manager_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    manager: Optional[UserResponse] = None
    location: Optional[LocationResponse] = None
    metatdata: Any

    customers_count: int = 0
    hub_products_count: int = 0
    hub_agents_count: int = 0

    model_config = dict(from_attributes=True)

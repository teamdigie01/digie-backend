from pydantic import BaseModel, EmailStr, constr
from typing import Optional
from uuid import UUID
from datetime import datetime
from app.models.user_model import SexEnum, StatusEnum


class TenantBase(BaseModel):
    name: str
    sub_domain: str
    description: Optional[str] = None
    is_active: Optional[bool] = True
    email: str
    admin_id: Optional[UUID] = None


class TenantCreate(TenantBase):
    pass


class TenantUpdate(BaseModel):
    name: Optional[str] = None
    sub_domain: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    email: Optional[str] = None
    admin_id: Optional[UUID] = None


class UserResponse(BaseModel):
    """Schema for returning user data"""

    id: UUID
    first_name: str
    last_name: str
    email: EmailStr
    phone: Optional[str]
    sex: Optional[SexEnum]
    status: StatusEnum
    last_login: Optional[datetime]
    must_change_password: bool
    is_agent: bool
    agent_code: Optional[str]
    tenant_id: Optional[UUID]
    added_by_id: Optional[UUID]
    role_id: Optional[UUID]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TenantResponse(TenantBase):
    id: UUID
    created_at: datetime
    updated_at: datetime
    admin: Optional[UserResponse] = None

    # Counts instead of nested objects
    users_count: int = 0
    customers_count: int = 0
    hubs_count: int = 0
    products_count: int = 0
    locations_count: int = 0

    model_config = dict(from_attributes=True)

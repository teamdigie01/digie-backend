from pydantic import BaseModel, EmailStr, constr
from typing import Optional
from uuid import UUID
from datetime import datetime
from app.models.user_model import SexEnum, StatusEnum


# ---------- USER RESPONSE (READ) ----------
class UserResponse(BaseModel):
    """Schema for returning user data"""

    id: UUID
    first_name: str
    last_name: str
    email: EmailStr
    phone: Optional[str]
    sex: Optional[SexEnum]
    status: Optional[StatusEnum]
    last_login: Optional[datetime]
    must_change_password: Optional[bool]
    is_agent: Optional[bool]
    agent_code: Optional[str]
    tenant_id: Optional[UUID]
    added_by_id: Optional[UUID]
    role_id: Optional[UUID]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    tenant: Optional[str]
    role: Optional[str]

    class Config:
        from_attributes = True


# ---------- USER CREATE ----------
class UserCreate(BaseModel):
    """Schema for creating a new user (password auto-generated)"""

    first_name: str
    last_name: str
    email: EmailStr
    phone: Optional[str] = None
    sex: Optional[SexEnum] = None
    tenant_id: Optional[UUID] = None
    role_id: Optional[UUID] = None
    is_agent: Optional[bool] = False
    agent_code: Optional[str] = None
    is_manager: Optional[bool] = False 
    hub_id: Optional[UUID] = None 


# ---------- USER UPDATE ----------
class UserUpdate(BaseModel):
    """Schema for updating an existing user"""

    first_name: Optional[str]
    last_name: Optional[str]
    phone: Optional[str]
    sex: Optional[SexEnum]
    role_id: Optional[UUID]
    tenant_id: Optional[UUID]
    is_agent: Optional[bool]
    agent_code: Optional[str]

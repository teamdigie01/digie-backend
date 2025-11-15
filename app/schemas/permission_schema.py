from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime


class PermissionBase(BaseModel):
    """Shared attributes for permissions."""

    name: str
    code: str
    description: Optional[str] = None


class PermissionCreate(PermissionBase):
    """Schema for creating a new permission."""

    role_ids: Optional[List[UUID]] = []


class PermissionUpdate(BaseModel):
    """Schema for updating an existing permission."""

    name: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None
    role_ids: Optional[List[str]] = None


class PermissionResponse(PermissionBase):
    """Schema returned for GET permission records."""

    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

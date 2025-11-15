from pydantic import BaseModel
from typing import List, Optional
from uuid import UUID
from datetime import datetime
from app.schemas.permission_schema import PermissionResponse


class RoleBase(BaseModel):
    """Shared base attributes for roles."""
    name: str


class RoleCreate(RoleBase):
    """Schema for creating a new role."""
    permission_ids: Optional[List[UUID]] = []


class RoleUpdate(BaseModel):
    """Schema for updating an existing role."""
    name: Optional[str] = None
    permission_ids: Optional[List[UUID]] = []


class RoleResponse(RoleBase):
    """Schema returned for role records, with permissions."""
    id: UUID
    created_at: datetime
    updated_at: datetime
    permissions: List[PermissionResponse] = []

    class Config:
        orm_mode = True

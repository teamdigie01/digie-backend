from pydantic import BaseModel, Field
from uuid import UUID
from typing import Optional
from datetime import datetime

# -------------------------------
# Base Schema
# -------------------------------
class DistrictBase(BaseModel):
    name: str = Field(..., max_length=100, description="Name of the district")


# -------------------------------
# Schema for creating a district
# -------------------------------
class DistrictCreate(DistrictBase):
    pass


# -------------------------------
# Schema for updating a district
# -------------------------------
class DistrictUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100, description="Updated name of the district")


# -------------------------------
# Schema for response
# -------------------------------
class DistrictResponse(BaseModel):
    id: UUID
    name: str
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

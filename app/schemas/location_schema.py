from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime
from enum import Enum


class SettingEnum(str, Enum):
    RURAL = "rural"
    URBAN = "urban"
    SEMI_URBAN = "semi_urban"


class LocationBase(BaseModel):
    name: str
    tenant_id: UUID
    district_id: UUID
    location_lang: Optional[str] = None
    location_lat: Optional[str] = None
    setting: SettingEnum
    description: Optional[str] = None


class LocationCreate(LocationBase):
    pass


class LocationUpdate(BaseModel):
    name: Optional[str] = None
    tenant_id: Optional[UUID] = None
    district_id: Optional[UUID] = None
    location_lang: Optional[str] = None
    location_lat: Optional[str] = None
    setting: Optional[SettingEnum] = None
    description: Optional[str] = None


class LocationResponse(LocationBase):
    id: UUID
    district_name: Optional[str] = None
    hubs_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

from sqlalchemy import Column, String, Text, ForeignKey, UUID, Enum as SAEnum # <-- 1. Import SAEnum
from sqlalchemy.orm import relationship
from .base_model import BaseModel
from enum import Enum as PyEnum


class SettingEnum(str, PyEnum):
    RURAL = "rural"
    URBAN = "urban"
    SEMI_URBAN = "semi_urban"
    

class Location(BaseModel):
    """Location details for tenants."""

    __tablename__ = "locations"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    name = Column(String(100), nullable=False, unique=True)
    district_id = Column(UUID(as_uuid=True), ForeignKey("districts.id"), nullable=False)
    location_lang = Column(String(255), nullable=True)
    location_lat = Column(String(255), nullable=True)
    setting = Column(SAEnum(
        'rural', 'urban', 'semi_urban', 
        name='settingenum', 
        native_enum=False
    ), nullable=False)

    description = Column(Text, nullable=True)

    tenant = relationship(
        "Tenant", 
        back_populates="locations",
        foreign_keys="[Location.tenant_id]"
    )
    district = relationship(
        "District", 
        back_populates="locations",
        foreign_keys="[Location.district_id]"
    )
    hubs = relationship("Hub", back_populates="location")
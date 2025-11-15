from sqlalchemy import Column, String, Text, ForeignKey, UUID
from sqlalchemy.orm import relationship
from .base_model import BaseModel


class District(BaseModel):
    """District details for tenants"""

    __tablename__ = "districts"

    name = Column(String(100), nullable=False)

    locations = relationship("Location", back_populates="district")

from sqlalchemy import Column, String, Text, ForeignKey, UUID
from sqlalchemy.orm import relationship
from .base_model import BaseModel

class Branding(BaseModel):
    """Branding details for tenants"""

    __tablename__ = "brandings"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    logo_url = Column(String(255), nullable=True)
    primary_color = Column(String(7), nullable=True) 
    secondary_color = Column(String(7), nullable=True)  
    favicon_url = Column(String(255), nullable=True)
    
    tenant = relationship("Tenant", back_populates="branding")
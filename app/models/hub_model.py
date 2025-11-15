from sqlalchemy import Column, String, ForeignKey, UUID
from sqlalchemy.orm import relationship
from .base_model import BaseModel

class Hub(BaseModel):
    """Hub details for tenants."""

    __tablename__ = "hubs"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    hub_name = Column(String(100), nullable=False)
    location_id = Column(UUID(as_uuid=True), ForeignKey("locations.id"), nullable=False)
    manager_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    tenant = relationship("Tenant", back_populates="hubs")
    
    manager = relationship(
        "User", 
        back_populates="managed_hub", 
        foreign_keys=[manager_id]
    )
    
    location = relationship("Location", back_populates="hubs")

    customers = relationship(
        "Customer", 
        back_populates="hub", 
        foreign_keys="[Customer.hub_id]"
    )
    
    hub_products = relationship("HubProducts", back_populates="hub")
    hub_agents = relationship("HubAgent", back_populates="hub")
    sales = relationship("Sale", back_populates="hub", foreign_keys="[Sale.hub_id]")
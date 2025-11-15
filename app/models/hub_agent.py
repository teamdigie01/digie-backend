from sqlalchemy import Column, String, Text, ForeignKey, UUID, Boolean
from sqlalchemy.orm import relationship
from .base_model import BaseModel


class HubAgent(BaseModel):
    """Hub agents details for tenants"""

    __tablename__ = "hub_agents"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    hub_id = Column(UUID(as_uuid=True), ForeignKey("hubs.id"), nullable=False)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    is_manager = Column(Boolean, default=False)

    hub = relationship("Hub", back_populates="hub_agents")
    agent = relationship("User")

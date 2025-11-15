from sqlalchemy import Column, String, Text, UUID, ForeignKey, Enum as SAEnum, Integer, DateTime, Boolean
from sqlalchemy.orm import relationship
from .base_model import BaseModel
from enum import Enum as PyEnum

class InventoryMovementTypeEnum(str, PyEnum):
    INCOMING = "incoming"
    MAIN_TO_HUB = "main_to_hub"
    HUB_TO_HUB = "hub_to_hub"
    HUB_TO_AGENT = "hub_to_agent"
    AGENT_SALE = "agent_sale"
    WASTAGE = "wastage"
    AGENT_RETURN = "agent_return"
    HUB_RETURN = "hub_return"

class InventoryTransferStatusEnum(str, PyEnum):
    PENDING = "pending"
    IN_TRANSIT = "in_transit"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class InventoryMovement(BaseModel):
    __tablename__ = "inventory_movements"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    quantity = Column(Integer, nullable=False)

    movement_type = Column(SAEnum(
        'incoming', 'main_to_hub', 'hub_to_hub', 'hub_to_agent', 
        'agent_sale', 'wastage', 'agent_return', 'hub_return', 
        name='inventorymovementtypeenum', 
        native_enum=False 
    ), nullable=False)
    
    initiated_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    confirmed_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    from_main_warehouse = Column(Boolean, default=False, nullable=False)
    to_main_warehouse = Column(Boolean, default=False, nullable=False)
    
    from_hub_id = Column(UUID(as_uuid=True), ForeignKey("hubs.id"), nullable=True)
    to_hub_id = Column(UUID(as_uuid=True), ForeignKey("hubs.id"), nullable=True)
    
    from_agent_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    to_agent_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    transfer_status = Column(SAEnum(
        'pending', 'in_transit', 'completed', 'cancelled', 
        name='inventorytransferstatusenum',
        native_enum=False
    ), nullable=True)
    
    transferred_on = Column(DateTime, nullable=True)
    received_on = Column(DateTime, nullable=True)
    
    notes = Column(Text, nullable=True)

    product = relationship("Product")
    initiated_by = relationship("User", foreign_keys=[initiated_by_user_id])
    confirmed_by = relationship("User", foreign_keys=[confirmed_by_user_id])
    from_hub = relationship("Hub", foreign_keys=[from_hub_id])
    to_hub = relationship("Hub", foreign_keys=[to_hub_id])
    from_agent = relationship("User", foreign_keys=[from_agent_id])
    to_agent = relationship("User", foreign_keys=[to_agent_id])
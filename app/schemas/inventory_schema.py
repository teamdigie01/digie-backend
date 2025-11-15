from pydantic import BaseModel, Field, model_validator, ConfigDict
from uuid import UUID
from typing import Optional, List
from datetime import datetime

# Import the enums from your model
from app.models.inventory_movement import (
    InventoryMovementTypeEnum,
    InventoryTransferStatusEnum,
)

# ==========================================
#         RESPONSE SCHEMAS
# ==========================================


class InventoryMovementResponse(BaseModel):
    """Full response model for a single inventory movement ledger entry."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    quantity: int
    movement_type: InventoryMovementTypeEnum

    initiated_by_user_id: UUID
    confirmed_by_user_id: Optional[UUID] = None

    from_main_warehouse: bool
    to_main_warehouse: bool
    from_hub_id: Optional[UUID] = None
    to_hub_id: Optional[UUID] = None
    from_agent_id: Optional[UUID] = None
    to_agent_id: Optional[UUID] = None

    transfer_status: Optional[InventoryTransferStatusEnum] = None
    transferred_on: Optional[datetime] = None
    received_on: Optional[datetime] = None

    notes: Optional[str] = None
    created_at: datetime


class StockLocationBase(BaseModel):
    """Base for all stock-holding responses."""

    model_config = ConfigDict(from_attributes=True)
    product_id: UUID
    quantity: int
    product_name: str


class MainInventoryResponse(BaseModel):
    """Stock in the Main Warehouse."""

    model_config = ConfigDict(from_attributes=True)

    product_id: UUID
    product_name: str
    quantity: int
    product_unit_number: str
    last_restock_date: Optional[str] = None


class HubProductResponse(StockLocationBase):
    """Stock at a specific Hub."""

    hub_id: UUID
    hub_name: str


class AgentStockResponse(StockLocationBase):
    """Stock held by a specific Agent."""

    agent_id: UUID
    agent_name: str
    hub_id: Optional[UUID]  # The agent's assigned hub
    hub_name: Optional[str] = None


# ==========================================
#          REQUEST BODY SCHEMAS
# ==========================================


class StockReceiveRequest(BaseModel):
    """For receiving new stock from a supplier into the main warehouse."""

    product_id: UUID
    quantity: int = Field(..., gt=0)
    notes: Optional[str] = None


class TransferMainToHubRequest(BaseModel):
    """For initiating a transfer from the main warehouse to a hub."""

    product_id: UUID
    quantity: int = Field(..., gt=0)
    to_hub_id: UUID
    notes: Optional[str] = None


class TransferHubToHubRequest(BaseModel):
    """For initiating a transfer from one hub to another."""

    product_id: UUID
    quantity: int = Field(..., gt=0)
    from_hub_id: UUID
    to_hub_id: UUID
    notes: Optional[str] = None

    @model_validator(mode="after")
    def check_hubs(self) -> "TransferHubToHubRequest":
        if self.from_hub_id == self.to_hub_id:
            raise ValueError("From and To hubs cannot be the same.")
        return self


class AssignAgentRequest(BaseModel):
    """For assigning stock from a hub to one of its agents."""

    product_id: UUID
    quantity: int = Field(..., gt=0)
    to_agent_id: UUID
    notes: Optional[str] = None


class ReturnAgentToHubRequest(BaseModel):
    """For an agent returning stock to their assigned hub."""

    product_id: UUID
    quantity: int = Field(..., gt=0)
    from_agent_id: UUID
    notes: Optional[str] = None


class LogSaleRequest(BaseModel):
    """For an agent logging a sale, which removes stock."""

    product_id: UUID
    quantity: int = Field(..., gt=0)
    agent_id: UUID
    notes: Optional[str] = "Sale to customer"


class LogWastageRequest(BaseModel):
    """For logging lost or damaged stock from any location."""

    product_id: UUID
    quantity: int = Field(..., gt=0)
    # Location type must be one of these three strings
    location_type: str = Field(..., pattern="^(main|hub|agent)$")
    # For hub/agent, this is hub_id/agent_id. For main, it can be the tenant_id or user_id (it's just for logging).
    location_id: UUID
    notes: str

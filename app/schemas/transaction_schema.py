from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID
from typing import Optional, List
from datetime import datetime

# Import enums from your models
from app.models.transaction_model import (
    PaymentMethodEnum,
    TransactionStatusEnum,
    ReconciliationStatusEnum,
)
from app.models.token_model import TokenStatusEnum

# ---
# Supporting Schemas
# ---


class TokenResponse(BaseModel):
    """A simple response for an issued token."""

    model_config = ConfigDict(from_attributes=True)
    token_value: str
    period_days: int
    status: TokenStatusEnum


class TransactionSaleResponse(BaseModel):
    """A simplified Sale object for nesting inside a Transaction."""

    model_config = ConfigDict(from_attributes=True)
    id: UUID
    customer_id: UUID
    product_id: UUID


class TransactionUserResponse(BaseModel):
    """A simplified User object for nesting."""

    model_config = ConfigDict(from_attributes=True)
    id: UUID
    first_name: str
    last_name: str


# ---
# Main Transaction Schemas
# ---


class TransactionResponse(BaseModel):
    """A full response for a single transaction."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    amount: float
    status: TransactionStatusEnum
    payment_method: PaymentMethodEnum
    description: Optional[str] = None
    created_at: datetime

    sale: Optional[TransactionSaleResponse] = None  # Nested sale info
    token: Optional[TokenResponse] = None  # Nested token info
    created_by: Optional[TransactionUserResponse] = None  # Nested agent/user info

    reconciliation_status: ReconciliationStatusEnum
    reconciled_by: Optional[TransactionUserResponse] = None  # Nested manager info
    reconciled_at: Optional[datetime] = None


class ReconciliationRequest(BaseModel):
    """Used by a MANAGER to reconcile a list of cash transactions."""

    transaction_ids: List[UUID]


class ReconciliationResponse(BaseModel):
    """Response after a successful reconciliation."""

    total_reconciled: int
    total_amount: float


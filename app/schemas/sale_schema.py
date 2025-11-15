from pydantic import BaseModel, Field, ConfigDict, EmailStr
from uuid import UUID
from typing import Optional, List
from datetime import datetime

# Import the enums from your models
from app.models.sales_model import PaymentTypeEnum
from app.models.transaction_model import (
    PaymentMethodEnum,
    TransactionStatusEnum,
    ReconciliationStatusEnum,
)
from app.models.token_model import TokenStatusEnum
from app.schemas.customer_schema import CustomerResponse, AgentResponse

# ==========================================
# Base Response Schemas
# (These are needed for the SaleResponse)
# ==========================================


class TokenResponse(BaseModel):
    """A simple response for an issued token."""

    model_config = ConfigDict(from_attributes=True)

    token_value: str
    period_days: int
    status: TokenStatusEnum


class TransactionResponse(BaseModel):
    """A full response for a single transaction."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    amount: float
    status: TransactionStatusEnum
    payment_method: PaymentMethodEnum
    description: Optional[str] = None
    created_at: datetime

    token_id: Optional[UUID] = None
    created_by_user_id: Optional[UUID] = None

    reconciliation_status: ReconciliationStatusEnum
    reconciled_by_user_id: Optional[UUID] = None
    reconciled_at: Optional[datetime] = None


# ==========================================
# New Nested Schemas for Sale Response
# ==========================================


class ProductSaleResponse(BaseModel):
    """A minimal Product response to nest inside a Sale."""

    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    price: float
    unit_number: str


# ==========================================
# Main Sale Schemas
# ==========================================


class SaleResponse(BaseModel):
    """
    A full response for a single sale, including all related items.
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    payment_type: PaymentTypeEnum
    balance: float
    created_at: datetime

    # --- UPDATED FIELDS ---
    product: Optional[ProductSaleResponse] = None  # <-- Now a nested object
    hub_id: UUID  # We can nest this too if you want
    customer: Optional[CustomerResponse] = None
    agent: Optional[AgentResponse] = None  # <-- Now a nested object

    transactions: List[TransactionResponse] = []
    tokens: List[TokenResponse] = []


class SaleCreateRequest(BaseModel):
    """
    Used by an AGENT to create a new sale (Flow 1).
    This ONLY registers the sale and moves the stock. No payment is made here.
    """

    customer_id: UUID
    product_id: UUID
    payment_type: PaymentTypeEnum  # e.g., 'pay_go' or 'full_payment'


class SaleCreateResponse(BaseModel):
    """What we return after a sale is created."""

    sale: SaleResponse
    # No token is issued on creation


# ==========================================
# Token Purchase Schemas (The New Flow)
# ==========================================


class TokenPriceOptionResponse(BaseModel):
    """A single calculated price option to show in the app (the "menu")."""

    period_days: int
    price: float
    description: str


class PurchaseTokenRequest(BaseModel):
    """
    The new, simpler request body for purchasing a token (Flow 2 & 3).
    The agent just selects the token period and payment method.
    """

    payment_method: PaymentMethodEnum
    token_period_days: int  # 7, 30, or 0 (for life-time)


class PurchaseTokenResponse(BaseModel):
    """What we return after a token is purchased."""

    transaction: TransactionResponse
    issued_token: TokenResponse
    sale_balance: float
    # This will be populated if this payment also triggered a life-time token
    issued_lifetime_token: Optional[TokenResponse] = None


class PurchaseTokenMobileRequest(BaseModel):
    """
    Used to initiate a USSD push payment for a token.
    """

    token_period_days: int
    mobile_money_operator_ref_id: str
    mobile_phone: str

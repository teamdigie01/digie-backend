from pydantic import BaseModel, ConfigDict, EmailStr, Field
from uuid import UUID
from typing import Optional, List
from datetime import datetime

# Import the enums from your models
from app.models.kyc_model import KYCDocumentTypeEnum, KYCStatusEnum
from app.models.customer_model import CustomerStatusEnum

# ==========================================
# KYC Schemas
# ==========================================

class KYCResponse(BaseModel):
    """Response schema for a KYC document."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    document_type: KYCDocumentTypeEnum
    document_number: str
    verified: KYCStatusEnum
    document_image_front: Optional[str] = None
    document_image_back: Optional[str] = None
    created_at: datetime

class KYCStatusUpdateRequest(BaseModel):
    """Schema for a manager to verify or reject a pending KYC doc."""
    verified: KYCStatusEnum

# ==========================================
# Customer Schemas
# ==========================================

# --- Nested Schemas for Customer Response ---

class _CustomerAgentResponse(BaseModel):
    """Simplified agent info for the customer response."""
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    first_name: str
    last_name: str

class _CustomerHubResponse(BaseModel):
    """Simplified hub info for the customer response."""
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    hub_name: str

# --- Main Customer Schemas ---

class CustomerResponse(BaseModel):
    """Full customer profile, including hub, agent, and KYC docs."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    account_number: str
    first_name: str
    last_name: str
    email: Optional[EmailStr] = None
    phone: str
    address: Optional[str] = None
    status: CustomerStatusEnum
    
    hub: Optional[_CustomerHubResponse] = None # Nested hub object
    added_by: Optional[_CustomerAgentResponse] = None # Nested agent object
    kyc_docs: List[KYCResponse] = [] # List of their KYC docs
    
    created_at: datetime

class CustomerUpdateRequest(BaseModel):
    """Schema for updating a customer's basic details."""
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    address: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None

class CustomerStatusUpdateRequest(BaseModel):
    """Schema for activating or deactivating a customer."""
    status: CustomerStatusEnum

# ==========================================
# Auth Schemas (for Customer)
# ==========================================

class CustomerLoginRequest(BaseModel):
    """Schema for customer sign-in."""
    account_number: str
    password: str
    
class AgentResponse(BaseModel):
    """Simplified agent/user info for nesting."""
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    first_name: str
    last_name: str
from pydantic import BaseModel, ConfigDict, Field, EmailStr
from uuid import UUID
from typing import Optional

# Import the enums from your models
from app.models.tenant_settings_model import CurrencyEnum, TimezoneEnum
from app.models.tenant_integrations_model import PaymentGatewayEnum, PaymentEnvironmentEnum

# ==========================================
# Component Schemas (for the response)
# ==========================================

class TenantDetails(BaseModel):
    """Details from the main Tenant model."""
    model_config = ConfigDict(from_attributes=True)
    
    name: str  # The Company Name
    sub_domain: str
    email: EmailStr

class BrandingDetails(BaseModel):
    """Details from the Branding model."""
    model_config = ConfigDict(from_attributes=True)
    
    logo_url: Optional[str] = None
    favicon_url: Optional[str] = None
    primary_color: Optional[str] = None
    secondary_color: Optional[str] = None

class TenantSettingsResponse(BaseModel):
    """The non-sensitive settings for a tenant."""
    model_config = ConfigDict(from_attributes=True)
    
    currency: CurrencyEnum
    timezone: TimezoneEnum

class TenantIntegrationsResponse(BaseModel):
    """The non-sensitive integration settings. Secrets are hidden."""
    model_config = ConfigDict(from_attributes=True)
    
    sms_sender_id: Optional[str] = None
    payment_gateway: PaymentGatewayEnum
    payment_public_key: Optional[str] = None
    payment_secret_key_set: bool = False # We only show if the key is set
    payment_environment: PaymentEnvironmentEnum # We show if it's 'live' or 'test'

# ==========================================
# Main Response Schema
# ==========================================

class TenantGeneralSettingsResponse(BaseModel):
    """The unified response for all settings."""
    details: TenantDetails
    branding: BrandingDetails
    settings: TenantSettingsResponse
    integrations: TenantIntegrationsResponse
    
    # This field will be populated with warnings, e.g., "test mode"
    warning: Optional[str] = None 

# ==========================================
# Update Schemas (What the user sends)
# ==========================================

class TenantDetailsUpdate(BaseModel):
    """Schema to update the Tenant's core details."""
    name: Optional[str] = Field(None, min_length=2)
    email: Optional[EmailStr] = None
    sub_domain: Optional[str] = Field(None, min_length=3, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

class BrandingColorsUpdate(BaseModel):
    """Schema to update colors."""
    primary_color: Optional[str] = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")
    secondary_color: Optional[str] = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")

class TenantSettingsUpdate(BaseModel):
    """Schema to update basic settings."""
    currency: Optional[CurrencyEnum] = None
    timezone: Optional[TimezoneEnum] = None

class TenantIntegrationsUpdate(BaseModel):
    """Schema to update integrations. Secrets are write-only."""
    sms_sender_id: Optional[str] = Field(None, max_length=11)
    payment_gateway: Optional[PaymentGatewayEnum] = None
    payment_public_key: Optional[str] = None
    payment_secret_key: Optional[str] = None # This is never returned
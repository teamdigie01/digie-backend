from pydantic import BaseModel, ConfigDict, Field, EmailStr
from uuid import UUID
from typing import Optional

# ==========================================
# Component Schemas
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

# ==========================================
# Main Response Schema
# ==========================================

class TenantSettingsResponse(BaseModel):
    """
    A unified object containing all tenant settings.
    """
    details: TenantDetails
    branding: BrandingDetails

# ==========================================
# Update Schemas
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
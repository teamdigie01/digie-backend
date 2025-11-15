from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID
from typing import Optional


class BrandingBase(BaseModel):
    logo_url: Optional[str] = None
    favicon_url: Optional[str] = None
    primary_color: Optional[str] = Field(
        None, description="Hex color code (e.g., #FFFFFF)", pattern=r"^#[0-9a-fA-F]{6}$"
    )
    secondary_color: Optional[str] = Field(
        None, description="Hex color code (e.g., #107272)", pattern=r"^#[0-9a-fA-F]{6}$"
    )


class BrandingResponse(BrandingBase):
    """The full branding details for a tenant."""

    model_config = ConfigDict(from_attributes=True)
    tenant_id: UUID


class BrandingUpdate(BrandingBase):
    """The schema for updating text-based branding details."""

    # All fields are optional
    pass

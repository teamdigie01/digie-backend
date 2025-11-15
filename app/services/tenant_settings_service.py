from sqlalchemy.orm import Session
from uuid import UUID
from fastapi import HTTPException, UploadFile
from typing import Optional

# --- 1. Import the database models directly ---
from app.models.tenant_model import Tenant
from app.models.branding_model import Branding

from app.schemas import tenant_settings_schema as schemas
from app.services.branding_service import BrandingService  # Keep this for file logic
from app.exceptions import UserValidationError


class TenantSettingsService:
    def __init__(self, db: Session):
        self.db = db
        # We still need BrandingService for its file-saving and get-or-create logic
        self.branding_service = BrandingService(db)

    def get_tenant_settings(self, tenant_id: UUID) -> schemas.TenantSettingsResponse:
        """
        Gets the combined settings from the Tenant and Branding tables.
        """
        # --- 2. Get data from the Tenant model *directly* ---
        tenant = self.db.query(Tenant).filter(Tenant.id == tenant_id).first()
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")

        # 3. Get data from the Branding model (this will create an empty one if needed)
        branding = self.branding_service.get_branding(tenant_id)

        # --- 4. THIS IS THE FIX ---
        # The 'tenant' and 'branding' variables are already fresh SQLAlchemy models.
        # The db.refresh() calls were unnecessary and were causing the crash.
        # We can now return them directly.

        return schemas.TenantSettingsResponse(
            details=tenant, branding=branding  # Pydantic will auto-map the fields
        )

    def get_tenant_logos_name(self, sub_domain: str):
        """
        Gets the combined settings from the Tenant and Branding tables.
        """
        print(sub_domain)
        tenant = self.db.query(Tenant).filter(Tenant.sub_domain == sub_domain).first()
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")

        branding = self.branding_service.get_branding(tenant.id)

        return {
            "logo_url": branding.logo_url,
            "favicon_url": branding.favicon_url,
            "name": tenant.name,
        }

    def update_tenant_details(
        self, tenant_id: UUID, data: schemas.TenantDetailsUpdate
    ) -> schemas.TenantSettingsResponse:
        """
        Updates the Tenant's core details: name, email, and sub_domain.
        Performs critical uniqueness checks.
        """
        # Fetch the Tenant model *directly*
        tenant = self.db.query(Tenant).filter(Tenant.id == tenant_id).first()
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")

        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            raise UserValidationError("No data provided to update.")

        # --- Check for Uniqueness ---
        if "name" in update_data and data.name != tenant.name:
            if (
                self.db.query(Tenant)
                .filter(Tenant.name == data.name, Tenant.id != tenant_id)
                .first()
            ):
                raise UserValidationError(
                    message="A tenant with this name already exists."
                )
            tenant.name = data.name

        if "email" in update_data and data.email != tenant.email:
            if (
                self.db.query(Tenant)
                .filter(Tenant.email == data.email, Tenant.id != tenant_id)
                .first()
            ):
                raise UserValidationError(
                    message="A tenant with this email already exists."
                )
            tenant.email = data.email

        if "sub_domain" in update_data and data.sub_domain != tenant.sub_domain:
            if (
                self.db.query(Tenant)
                .filter(Tenant.sub_domain == data.sub_domain, Tenant.id != tenant_id)
                .first()
            ):
                raise UserValidationError(message="This subdomain is already taken.")
            tenant.sub_domain = data.sub_domain

        try:
            self.db.commit()
            self.db.refresh(tenant)
        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error updating tenant details: {str(e)}")

        # Return the full, updated settings object
        return self.get_tenant_settings(tenant_id)

    def update_branding_colors(
        self, tenant_id: UUID, data: schemas.BrandingColorsUpdate
    ) -> schemas.TenantSettingsResponse:
        """
        Updates just the branding colors.
        """
        # BrandingService.update_branding handles the get-or-create logic
        self.branding_service.update_branding(tenant_id, data)

        # Return the full, updated settings object
        return self.get_tenant_settings(tenant_id)

    def upload_branding_file(
        self, tenant_id: UUID, file_type: str, file: UploadFile
    ) -> schemas.TenantSettingsResponse:
        """
        Uploads a logo or favicon.
        """
        # BrandingService.upload_branding_file handles the get-or-create logic
        self.branding_service.upload_branding_file(tenant_id, file_type, file)

        # Return the full, updated settings object
        return self.get_tenant_settings(tenant_id)

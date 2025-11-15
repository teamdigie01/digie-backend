from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional, Tuple
from fastapi import HTTPException, UploadFile
import logging
import requests

from app.models.tenant_model import Tenant
from app.models.tenant_settings_model import TenantSettings
from app.models.tenant_integrations_model import (
    TenantIntegrations, 
    PaymentGatewayEnum,
    PaymentEnvironmentEnum
)
from app.schemas import settings_schema as schemas

from app.services.branding_service import BrandingService # <-- 1. MAKE SURE THIS IS IMPORTED
from app.utils.security_util import encrypt_value, decrypt_value
from app.exceptions import UserValidationError


class SettingsService:
    def __init__(self, db: Session):
        self.db = db
        self.branding_service = BrandingService(db)

    # ==========================================
    # --- VALIDATION HELPERS ---
    # ==========================================
    
    def _validate_paychangu_key(self, secret_key: str) -> Tuple[bool, Optional[str], PaymentEnvironmentEnum]:
        """
        Makes a test call to PayChangu to validate a secret key.
        Returns: (is_valid, warning_message, environment_enum)
        """
        url = "https://api.paychangu.com/wallet-balance?currency=MWK"
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {secret_key}"
        }
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code in [401, 403]:
                return (False, "Invalid PayChangu API key.", PaymentEnvironmentEnum.NONE)

            if response.status_code != 200:
                return (False, "PayChangu API returned an error.", PaymentEnvironmentEnum.NONE)

            data = response.json()
            print(data)
            if data.get("status") == "success":
                env_str = data.get("data", {}).get("environment")
                
                if env_str == "live":
                    return (True, None, PaymentEnvironmentEnum.LIVE)
                else:
                     return (True, "Key is valid but in TEST mode.", PaymentEnvironmentEnum.TEST)
            
            return (False, "Unknown response from PayChangu.", PaymentEnvironmentEnum.NONE)

        except Exception as e:
            logging.warning(f"PayChangu validation failed: {e}")
            return (False, "Could not connect to PayChangu.", PaymentEnvironmentEnum.NONE)

    # ==========================================
    # --- SERVICE METHODS ---
    # ==========================================

    def _get_tenant_settings(self, tenant_id: UUID) -> TenantSettings:
        settings = self.db.query(TenantSettings).filter_by(tenant_id=tenant_id).first()
        if not settings:
            settings = TenantSettings(tenant_id=tenant_id)
            self.db.add(settings)
            self.db.commit()
            self.db.refresh(settings)
        return settings

    def _get_tenant_integrations(self, tenant_id: UUID) -> TenantIntegrations:
        integrations = self.db.query(TenantIntegrations).filter_by(tenant_id=tenant_id).first()
        if not integrations:
            integrations = TenantIntegrations(tenant_id=tenant_id)
            self.db.add(integrations)
            self.db.commit()
            self.db.refresh(integrations)
        return integrations

    def get_all_settings(self, tenant_id: UUID) -> schemas.TenantGeneralSettingsResponse:
        """
        Returns a unified object of all non-secret settings.
        """
        tenant = self.db.query(Tenant).filter(Tenant.id == tenant_id).first()
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")
            
        settings = self._get_tenant_settings(tenant_id)
        integrations = self._get_tenant_integrations(tenant_id)
        branding = self.branding_service.get_branding(tenant_id)

        integrations_response = schemas.TenantIntegrationsResponse(
            sms_sender_id=integrations.sms_sender_id,
            payment_gateway=integrations.payment_gateway,
            payment_public_key=integrations.payment_public_key,
            payment_secret_key_set=bool(integrations.payment_secret_key),
            payment_environment=integrations.payment_environment
        )

        return schemas.TenantGeneralSettingsResponse(
            details=tenant,
            branding=branding,
            settings=settings,
            integrations=integrations_response
        )

    def update_tenant_details(
        self, 
        tenant_id: UUID, 
        data: schemas.TenantDetailsUpdate
    ) -> schemas.TenantGeneralSettingsResponse:
        """
        Updates the Tenant's core details (name, email, sub_domain).
        """
        tenant = self.db.query(Tenant).filter(Tenant.id == tenant_id).first()
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")
        
        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            raise UserValidationError("No data provided to update.")
        
        if 'name' in update_data and data.name != tenant.name:
            if self.db.query(Tenant).filter(Tenant.name == data.name, Tenant.id != tenant_id).first():
                raise UserValidationError(message="A tenant with this name already exists.")
            tenant.name = data.name

        if 'email' in update_data and data.email != tenant.email:
            if self.db.query(Tenant).filter(Tenant.email == data.email, Tenant.id != tenant_id).first():
                raise UserValidationError(message="A tenant with this email already exists.")
            tenant.email = data.email

        if 'sub_domain' in update_data and data.sub_domain != tenant.sub_domain:
            if self.db.query(Tenant).filter(Tenant.sub_domain == data.sub_domain, Tenant.id != tenant_id).first():
                raise UserValidationError(message="This subdomain is already taken.")
            tenant.sub_domain = data.sub_domain
            
        try:
            self.db.commit()
            self.db.refresh(tenant)
        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error updating tenant details: {str(e)}")

        return self.get_all_settings(tenant_id)

    def update_branding_colors(
        self,
        tenant_id: UUID,
        data: schemas.BrandingColorsUpdate
    ) -> schemas.TenantGeneralSettingsResponse:
        """
        Updates just the branding colors.
        """
        self.branding_service.update_branding(tenant_id, data)
        return self.get_all_settings(tenant_id)

    def upload_branding_file(
        self,
        tenant_id: UUID,
        file_type: str,
        file: UploadFile
    ) -> schemas.TenantGeneralSettingsResponse:
        """
        Uploads a logo or favicon.
        """
        self.branding_service.upload_branding_file(tenant_id, file_type, file)
        return self.get_all_settings(tenant_id)

    def update_settings(
        self, tenant_id: UUID, data: schemas.TenantSettingsUpdate
    ) -> schemas.TenantGeneralSettingsResponse:
        """Updates the tenant's basic settings (currency, timezone)."""
        settings = self._get_tenant_settings(tenant_id)
        
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if value is not None:
                setattr(settings, key, value)
            
        self.db.commit()
        return self.get_all_settings(tenant_id)

    def update_integrations(
        self, tenant_id: UUID, data: schemas.TenantIntegrationsUpdate
    ) -> schemas.TenantGeneralSettingsResponse:
        """
        Updates the tenant's integrations.
        Validates and encrypts new secret keys if provided.
        """
        integrations = self._get_tenant_integrations(tenant_id)
        update_data = data.model_dump(exclude_unset=True)
        
        validation_warning: Optional[str] = None
        detected_environment = integrations.payment_environment 
        
        gateway_to_check = data.payment_gateway or integrations.payment_gateway

        # --- VALIDATION LOGIC ---
        if 'payment_secret_key' in update_data and update_data['payment_secret_key']:
            new_secret = update_data['payment_secret_key']
            is_valid = False
            
            if gateway_to_check == PaymentGatewayEnum.PAYCHANGU:
                is_valid, validation_warning, detected_environment = self._validate_paychangu_key(new_secret)
            elif gateway_to_check == PaymentGatewayEnum.NONE:
                is_valid = True
                detected_environment = PaymentEnvironmentEnum.NONE
            else:
                is_valid = True
                detected_environment = PaymentEnvironmentEnum.NONE
            
            if not is_valid:
                raise UserValidationError(validation_warning or "Invalid API secret key.")

        # --- SAVE LOGIC ---
        try:
            for key, value in update_data.items():
                if key == 'payment_secret_key' and value:
                    setattr(integrations, key, encrypt_value(value))
                elif value is not None:
                    setattr(integrations, key, value)
            
            if 'payment_secret_key' in update_data or 'payment_gateway' in update_data:
                 integrations.payment_environment = detected_environment

            self.db.commit()
            
            response = self.get_all_settings(tenant_id)
            response.warning = validation_warning
            return response
            
        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error saving integration settings: {e}")
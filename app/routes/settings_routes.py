from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional

from app.db.session import get_db
from app.models.user_model import User
from app.services.settings_service import SettingsService
from app.utils.auth_util import require_permissions
from app.schemas import settings_schema as schemas

router = APIRouter(prefix="/settings", tags=["Tenant Settings"])


@router.get(
    "/",
    response_model=schemas.TenantGeneralSettingsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get all tenant settings",
)
def get_all_tenant_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:read_settings")),
):
    """
    Get all settings for the tenant, including currency, timezone,
    and non-secret integration details.
    """
    service = SettingsService(db)
    return service.get_all_settings(tenant_id=current_user.tenant_id)


@router.put(
    "/general",
    response_model=schemas.TenantGeneralSettingsResponse,
    status_code=status.HTTP_200_OK,
    summary="Update general settings",
)
def update_general_settings(
    data: schemas.TenantSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:update_settings")),
):
    """
    Update the tenant's general settings (currency, timezone).
    """
    service = SettingsService(db)
    return service.update_settings(tenant_id=current_user.tenant_id, data=data)


@router.put(
    "/integrations",
    response_model=schemas.TenantGeneralSettingsResponse,
    status_code=status.HTTP_200_OK,
    summary="Update integrations (API keys, SMS)",
)
def update_integrations(
    data: schemas.TenantIntegrationsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:update_settings")),
):
    """
    Update the tenant's integration settings.
    Secret keys are write-only and will be encrypted.
    The response will only show *if* a key is set.
    """
    service = SettingsService(db)
    return service.update_integrations(tenant_id=current_user.tenant_id, data=data)

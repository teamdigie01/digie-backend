from fastapi import APIRouter, Depends, status, HTTPException, File, Form, UploadFile
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional

from app.db.session import get_db
from app.models.user_model import User
from app.services.tenant_settings_service import TenantSettingsService
from app.utils.auth_util import require_permissions
from app.schemas import tenant_settings_schema as schemas
from app.exceptions import UserValidationError

router = APIRouter(prefix="/tenant-settings", tags=["Tenant Settings"])


@router.get(
    "/",
    response_model=schemas.TenantSettingsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get all tenant settings",
)
def get_tenant_settings_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:read_settings")),
):
    """
    Get all settings for the tenant, including company details,
    branding, and colors.
    """
    service = TenantSettingsService(db)
    return service.get_tenant_settings(tenant_id=current_user.tenant_id)


@router.get(
    "/{sub_domain}", status_code=status.HTTP_200_OK, summary="Get tenant logos and name"
)
def get_tenant_logos_name_route(
    sub_domain: str,
    db: Session = Depends(get_db),
):
    """
    Get tenant logos and name
    """
    service = TenantSettingsService(db)
    return service.get_tenant_logos_name(sub_domain=sub_domain)


@router.put(
    "/details",
    response_model=schemas.TenantSettingsResponse,
    status_code=status.HTTP_200_OK,
    summary="Update company details (e.g., name)",
)
def update_tenant_details_route(
    data: schemas.TenantDetailsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:update_settings")),
):
    """
    Update the tenant's company name.
    'sub_domain' cannot be changed via this endpoint.
    """
    service = TenantSettingsService(db)
    try:
        return service.update_tenant_details(
            tenant_id=current_user.tenant_id, data=data
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put(
    "/branding-colors",
    response_model=schemas.TenantSettingsResponse,
    status_code=status.HTTP_200_OK,
    summary="Update branding colors",
)
def update_branding_colors_route(
    data: schemas.BrandingColorsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:update_settings")),
):
    """
    Update the tenant's primary and secondary colors.
    """
    service = TenantSettingsService(db)
    return service.update_branding_colors(tenant_id=current_user.tenant_id, data=data)


@router.post(
    "/upload-logo",
    response_model=schemas.TenantSettingsResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload tenant logo",
)
def upload_logo_route(
    file: UploadFile = File(..., description="The logo file (e.g., .png, .jpg)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:update_settings")),
):
    """
    Upload a new logo for the tenant.
    """
    service = TenantSettingsService(db)
    return service.upload_branding_file(
        tenant_id=current_user.tenant_id, file_type="logo", file=file
    )


@router.post(
    "/upload-favicon",
    response_model=schemas.TenantSettingsResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload tenant favicon",
)
def upload_favicon_route(
    file: UploadFile = File(..., description="The favicon file (e.g., .ico, .png)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("tenant:update_settings")),
):
    """
    Upload a new favicon for the tenant.
    """
    service = TenantSettingsService(db)
    return service.upload_branding_file(
        tenant_id=current_user.tenant_id, file_type="favicon", file=file
    )

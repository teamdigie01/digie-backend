from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List

from app.db.session import get_db
from app.models.user_model import User
from app.schemas.product_category_schema import (
    ProductCategoryCreate,
    ProductCategoryUpdate,
    ProductCategoryResponse,
)
from app.schemas.common_schema import ActionResponse
from app.services.product_category_service import ProductCategoryService
from app.utils.auth_util import require_permissions

router = APIRouter(
    prefix="/product-category",
    tags=["Product Categories"],
)


# ---------- GET ALL ----------
@router.get(
    "/",
    status_code=status.HTTP_200_OK,
)
def get_all_categories_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("category:read")),
):
    """Retrieve all product categories for the current user's tenant."""
    service = ProductCategoryService(db=db)
    return service.get_all_categories(tenant_id=current_user.tenant_id)


# ---------- GET BY ID ----------
@router.get(
    "/{category_id}",
    status_code=status.HTTP_200_OK,
)
def get_category_by_id_route(
    category_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("category:read")),
):
    """Retrieve a product category by ID."""
    service = ProductCategoryService(db=db)
    return service.get_category_by_id(category_id, tenant_id=current_user.tenant_id)


# ---------- CREATE ----------
@router.post(
    "/",
    response_model=ActionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_category_route(
    category_data: ProductCategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("category:create")),
):
    """Create a new product category for the current user's tenant."""
    service = ProductCategoryService(db=db)
    return service.create_category(category_data, current_user.tenant_id)


# ---------- UPDATE ----------
@router.put(
    "/{category_id}",
    response_model=ActionResponse,
    status_code=status.HTTP_200_OK,
)
def update_category_route(
    category_id: UUID,
    updates: ProductCategoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("category:update")),
):
    """Update an existing product category."""
    service = ProductCategoryService(db=db)
    return service.update_category(
        category_id, tenant_id=current_user.tenant_id, updates=updates
    )


# ---------- DELETE ----------
@router.delete(
    "/{category_id}",
    response_model=ActionResponse,
    status_code=status.HTTP_200_OK,
)
def delete_category_route(
    category_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("category:delete")),
):
    """Delete a product category for the current tenant."""
    service = ProductCategoryService(db=db)
    return service.delete_category(category_id, tenant_id=current_user.tenant_id)

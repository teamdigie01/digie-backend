from sqlalchemy.orm import Session
from sqlalchemy import func
from uuid import UUID
from fastapi import HTTPException
from typing import List

from app.models.product_category import ProductCategory
from app.models.product_model import Product
from app.schemas.product_category_schema import (
    ProductCategoryCreate,
    ProductCategoryUpdate,
)
from app.exceptions import UserValidationError


class ProductCategoryService:
    """Service for managing product categories."""

    def __init__(self, db: Session):
        self.db = db

    # ---------- Get all categories ----------
    def get_all_categories(self, tenant_id: UUID):
        """Retrieve all categories for a tenant with product counts."""
        categories = (
            self.db.query(
                ProductCategory,
                func.count(Product.id).label("product_count"),
            )
            .outerjoin(Product, Product.category_id == ProductCategory.id)
            .filter(ProductCategory.tenant_id == tenant_id)
            .group_by(ProductCategory.id)
            .order_by(ProductCategory.created_at.desc())
            .all()
        )

        # Convert to dict format for consistent response
        return [
            {
                "id": cat.ProductCategory.id,
                "name": cat.ProductCategory.name,
                "description": cat.ProductCategory.description,
                "tenant_id": cat.ProductCategory.tenant_id,
                "status": cat.ProductCategory.status,
                "created_at": cat.ProductCategory.created_at,
                "updated_at": cat.ProductCategory.updated_at,
                "product_count": cat.product_count,
            }
            for cat in categories
        ]

    # ---------- Get category by ID ----------
    def get_category_by_id(self, category_id: UUID, tenant_id: UUID):
        """Retrieve a single category with its product count."""
        result = (
            self.db.query(
                ProductCategory,
                func.count(Product.id).label("product_count"),
            )
            .outerjoin(Product, Product.category_id == ProductCategory.id)
            .filter(
                ProductCategory.id == category_id,
                ProductCategory.tenant_id == tenant_id,
            )
            .group_by(ProductCategory.id)
            .first()
        )

        if not result:
            raise HTTPException(status_code=404, detail="Product category not found")

        cat = result.ProductCategory
        return {
            "id": cat.id,
            "name": cat.name,
            "description": cat.description,
            "tenant_id": cat.tenant_id,
            "status": cat.status,
            "created_at": cat.created_at,
            "updated_at": cat.updated_at,
            "product_count": result.product_count,
        }

    # ---------- Create category ----------
    def create_category(self, data: ProductCategoryCreate, tenant_id: UUID):
        existing = (
            self.db.query(ProductCategory)
            .filter(
                ProductCategory.name == data.name,
                ProductCategory.tenant_id == tenant_id,
            )
            .first()
        )
        if existing:
            raise UserValidationError("A category with this name already exists")

        category = ProductCategory(
            name=data.name,
            description=data.description,
            tenant_id=tenant_id,
            status=data.status,
        )

        self.db.add(category)
        self.db.commit()
        self.db.refresh(category)

        return {"detail": f"Category '{category.name}' created successfully", "status": "success"}

    # ---------- Update category ----------
    def update_category(self, category_id: UUID, tenant_id: UUID, updates: ProductCategoryUpdate):
        category = (
            self.db.query(ProductCategory)
            .filter(
                ProductCategory.id == category_id,
                ProductCategory.tenant_id == tenant_id,
            )
            .first()
        )
        if not category:
            raise HTTPException(status_code=404, detail="Product category not found")

        if updates.name is not None:
            existing = (
                self.db.query(ProductCategory)
                .filter(
                    ProductCategory.name == updates.name,
                    ProductCategory.tenant_id == tenant_id,
                    ProductCategory.id != category_id,
                )
                .first()
            )
            if existing:
                raise UserValidationError("Another category with that name already exists")
            category.name = updates.name

        if updates.description is not None:
            category.description = updates.description

        if updates.status is not None:
            category.status = updates.status

        self.db.commit()
        self.db.refresh(category)

        return {"detail": f"Category '{category.name}' updated successfully", "status": "success"}

    # ---------- Delete category ----------
    def delete_category(self, category_id: UUID, tenant_id: UUID):
        category = (
            self.db.query(ProductCategory)
            .filter(
                ProductCategory.id == category_id,
                ProductCategory.tenant_id == tenant_id,
            )
            .first()
        )
        if not category:
            raise HTTPException(status_code=404, detail="Product category not found")

        self.db.delete(category)
        self.db.commit()

        return {"detail": f"Category '{category.name}' deleted successfully", "status": "success"}

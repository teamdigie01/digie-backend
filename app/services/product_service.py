from sqlalchemy.orm import Session, selectinload
from uuid import UUID
from fastapi import HTTPException, UploadFile
from typing import Optional, List
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime
import csv
from io import StringIO

from app.models.product_model import (
    Product,
    ProductPaymentMethod,
    ProductPaymentMethodEnum,
)
from app.models.product_category import ProductCategory
from app.models.token_model import Token, TokenStatusEnum
from app.schemas.product_schema import ProductCreate, ProductUpdate
from app.models.inventory_model import Inventory

# --- Updated imports ---
from app.models.inventory_movement import (
    InventoryMovement,
    InventoryMovementTypeEnum,
    InventoryTransferStatusEnum,
)
from app.exceptions import UserValidationError


class ProductService:
    def __init__(self, db: Session):
        self.db = db

    # ---------- Get all products ----------
    def get_all_products(self, tenant_id: UUID):
        products = (
            self.db.query(Product)
            .options(
                selectinload(Product.category),
                selectinload(Product.tokens),
                selectinload(Product.payment_methods),
            )
            .filter(Product.tenant_id == tenant_id)
            .order_by(Product.created_at.desc())
            .all()
        )

        return [
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "price": p.price,
                "tenant_id": p.tenant_id,
                "category": p.category,
                "tokens_count": len(p.tokens),
                "payment_methods": [pm.payment_method for pm in p.payment_methods],
                "created_at": p.created_at,
                "updated_at": p.updated_at,
                "unit_number": p.unit_number
            }
            for p in products
        ]

    # ---------- Get product by ID ----------
    def get_product_by_id(self, product_id: UUID, tenant_id: UUID):
        product = (
            self.db.query(Product)
            .options(
                selectinload(Product.category),
                selectinload(Product.tokens),
                selectinload(Product.payment_methods),
            )
            .filter(Product.id == product_id, Product.tenant_id == tenant_id)
            .first()
        )
        if not product:
            raise HTTPException(404, "Product not found for this tenant")

        return {
            "id": product.id,
            "name": product.name,
            "description": product.description,
            "price": product.price,
            "tenant_id": product.tenant_id,
            "category": product.category,
            "tokens_count": len(product.tokens),
            "payment_methods": [pm.payment_method for pm in product.payment_methods],
            "created_at": product.created_at,
            "updated_at": product.updated_at,
        }

    # ---------- Create product ----------
    def create_product(
        self,
        name: str,
        description: Optional[str],
        price: float,
        category_id: UUID,
        unit_number: str,
        warranty_period_days: Optional[int],
        payment_methods: List[ProductPaymentMethodEnum],
        initial_quantity: int = 0,
        tokens: Optional[UploadFile] = None,
        tenant_id: Optional[UUID] = None,
        added_by_id: Optional[UUID] = None,
    ):
        try:
            # Validate category
            category = (
                self.db.query(ProductCategory)
                .filter(
                    ProductCategory.id == category_id,
                    ProductCategory.tenant_id == tenant_id,
                )
                .first()
            )
            if not category:
                raise UserValidationError("Invalid category_id for this tenant")

            # --- 1. Check Product Name uniqueness ---
            existing_name = (
                self.db.query(Product)
                .filter(Product.name == name, Product.tenant_id == tenant_id)
                .first()
            )
            if existing_name:
                raise UserValidationError(
                    f"Product with name '{name}' already exists for this tenant"
                )

            # --- 2. Check Unit Number uniqueness ---
            existing_unit = (
                self.db.query(Product)
                .filter(
                    Product.unit_number == unit_number, Product.tenant_id == tenant_id
                )
                .first()
            )
            if existing_unit:
                raise UserValidationError(
                    f"Product with unit number '{unit_number}' already exists for this tenant"
                )

            # Create Product (but don't commit yet)
            product = Product(
                name=name,
                description=description,
                price=price,
                tenant_id=tenant_id,
                category_id=category_id,
                unit_number=unit_number,
                warranty_period_days=warranty_period_days,
            )
            self.db.add(product)
            self.db.flush()  # product.id is available

            # Add payment methods
            for method in payment_methods:
                pm = ProductPaymentMethod(
                    product_id=product.id, payment_method=method.value
                )
                self.db.add(pm)

            # --- FIX: Updated Main Warehouse (Inventory) creation ---
            # This is correct. It creates the stock record in the main warehouse.
            inventory_item = Inventory(
                tenant_id=tenant_id,
                product_id=product.id,
                quantity=initial_quantity,
                last_restock_date=datetime.utcnow().date(),
                added_by_id=added_by_id,
            )
            self.db.add(inventory_item)
            self.db.flush()

            # --- FIX: Updated Initial Inventory Movement (Ledger) creation ---
            # This block is updated to match the new ledger model.
            if initial_quantity > 0:
                movement = InventoryMovement(
                    tenant_id=tenant_id,
                    product_id=product.id,  # Link to product
                    quantity=initial_quantity,
                    movement_type=InventoryMovementTypeEnum.INCOMING,
                    initiated_by_user_id=added_by_id,
                    confirmed_by_user_id=added_by_id,  # Auto-confirm
                    to_main_warehouse=True,  # Stock goes to main warehouse
                    transfer_status=InventoryTransferStatusEnum.COMPLETED,
                    received_on=datetime.utcnow(),
                    notes="Initial stock for new product",
                )
                self.db.add(movement)

            # --- Process Tokens CSV with Uniqueness Checks ---
            new_tokens_to_add = []
            new_token_values = set()

            if tokens:
                try:
                    content = tokens.file.read().decode("utf-8")
                except UnicodeDecodeError:
                    raise UserValidationError(
                        "Invalid file encoding. Please use UTF-8."
                    )

                reader = csv.DictReader(StringIO(content))

                for i, row in enumerate(reader):
                    token_value = row.get("Unlock Keycode")
                    unit_number_row = row.get("Unit Number")
                    period_days = int(row.get("Duration (Days)", 0))

                    if not all([unit_number_row, token_value]):
                        continue

                    if token_value in new_token_values:
                        raise UserValidationError(
                            f"Duplicate token '{token_value}' found in CSV file on row {i+2}."
                        )

                    new_token_values.add(token_value)
                    new_tokens_to_add.append(
                        Token(
                            token_value=token_value,
                            product_id=product.id,
                            unit_number=unit_number_row,
                            status=TokenStatusEnum.ACTIVE,
                            period_days=period_days,
                        )
                    )

            # --- Check for Token duplicates *in the database* ---
            if new_token_values:
                existing_tokens = (
                    self.db.query(Token.token_value)
                    .filter(Token.token_value.in_(new_token_values))
                    .all()
                )

                if existing_tokens:
                    duplicate_token_value = existing_tokens[0][0]
                    raise UserValidationError(
                        f"Token '{duplicate_token_value}' already exists in the database."
                    )

            self.db.add_all(new_tokens_to_add)
            self.db.commit()
            self.db.refresh(product)

            return {
                "detail": f"Product '{product.name}' created successfully",
                "status": "success",
            }

        except (UserValidationError, SQLAlchemyError) as e:
            self.db.rollback()
            if "UniqueViolation" in str(e):
                raise UserValidationError(
                    f"A database unique constraint failed. Please check your data. Details: {e}"
                )
            print(e)
            raise e

    # ---------- Update product ----------
    def update_product(self, product_id: UUID, tenant_id: UUID, updates: ProductUpdate):
        product = (
            self.db.query(Product)
            .filter(Product.id == product_id, Product.tenant_id == tenant_id)
            .first()
        )
        if not product:
            raise HTTPException(404, "Product not found for this tenant")

        # Update simple fields
        for field in [
            "name",
            "description",
            "price",
            "unit_number",
            "warranty_period_days",
        ]:
            value = getattr(updates, field, None)
            if value is not None:
                setattr(product, field, value)

        # Update category
        if updates.category_id is not None:
            category = (
                self.db.query(ProductCategory)
                .filter(
                    ProductCategory.id == updates.category_id,
                    ProductCategory.tenant_id == tenant_id,
                )
                .first()
            )
            if not category:
                raise UserValidationError("Invalid category_id for this tenant")
            product.category_id = updates.category_id

        # Update payment methods
        if updates.payment_methods is not None:
            self.db.query(ProductPaymentMethod).filter(
                ProductPaymentMethod.product_id == product.id
            ).delete()
            for method in updates.payment_methods:
                pm = ProductPaymentMethod(
                    product_id=product.id, payment_method=method.value
                )
                self.db.add(pm)

        self.db.commit()
        self.db.refresh(product)
        return {
            "detail": f"Product '{product.name}' updated successfully",
            "status": "success",
        }

    # ---------- Delete product ----------
    def delete_product(self, product_id: UUID, tenant_id: UUID):
        # This error handling is still correct. The error will
        # now be a direct FK violation from 'inventory_movements'
        # which points to 'products.id'.
        product_name = "unknown"  # Define in case query fails
        try:
            product = (
                self.db.query(Product)
                .filter(Product.id == product_id, Product.tenant_id == tenant_id)
                .first()
            )
            if not product:
                raise HTTPException(404, "Product not found for this tenant")

            product_name = product.name

            self.db.delete(product)
            self.db.commit()

            return {
                "detail": f"Product '{product_name}' deleted successfully",
                "status": "success",
            }
        except SQLAlchemyError as e:
            print(e)
            self.db.rollback()
            if "ForeignKeyViolation" in str(e):
                raise HTTPException(
                    status_code=409,  # 409 Conflict
                    detail=f"Cannot delete product '{product_name}'. It is still referenced by other records (like inventory movements).",
                )
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
        except Exception as e:
            self.db.rollback()
            raise HTTPException(
                status_code=500, detail=f"An unexpected error occurred: {str(e)}"
            )

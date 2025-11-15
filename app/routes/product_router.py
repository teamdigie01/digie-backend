from fastapi import APIRouter, Depends, status, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional

from app.db.session import get_db
from app.models.user_model import User
from app.schemas.common_schema import ActionResponse
from app.schemas.product_schema import ProductUpdate
from app.services.product_service import ProductService
from app.utils.auth_util import require_permissions
from app.models.product_model import ProductPaymentMethodEnum

router = APIRouter(prefix="/product", tags=["Product Management"])

# ---------- Get All ----------
@router.get("/", status_code=status.HTTP_200_OK)
def get_all_products_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("product:read")),
):
    service = ProductService(db)
    return service.get_all_products(tenant_id=current_user.tenant_id)

# ---------- Get by ID ----------
@router.get("/{product_id}", status_code=status.HTTP_200_OK)
def get_product_by_id_route(
    product_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("product:read")),
):
    service = ProductService(db)
    return service.get_product_by_id(product_id, tenant_id=current_user.tenant_id)

# ---------- Create ----------
@router.post(
    "/",
    response_model=ActionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product_route(
    name: str = Form(...),
    description: Optional[str] = Form(None),
    price: float = Form(...),
    category_id: UUID = Form(...),
    unit_number: str = Form(...),
    warranty_period_days: Optional[int] = Form(None),
    initial_quantity: int = Form(0),
    payment_methods: List[str] = Form(...),
    tokens: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("product:create")),
):
    

    try:
        payment_methods_as_enum = [
            ProductPaymentMethodEnum(method.lower()) for method in payment_methods
        ]
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid payment method provided. Must be one of: {[e.value for e in ProductPaymentMethodEnum]}",
        )

    service = ProductService(db)
    return service.create_product(
        name=name,
        description=description,
        price=price,
        category_id=category_id,
        unit_number=unit_number,
        warranty_period_days=warranty_period_days,
        payment_methods=payment_methods_as_enum,
        initial_quantity=initial_quantity,
        tokens=tokens,
        tenant_id=current_user.tenant_id,
        added_by_id=current_user.id,
    )


# ---------- Update ----------
@router.put("/{product_id}", response_model=ActionResponse)
def update_product_route(
    product_id: UUID,
    updates: ProductUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("product:update")),
):
    service = ProductService(db)
    return service.update_product(product_id, tenant_id=current_user.tenant_id, updates=updates)

# ---------- Delete ----------
@router.delete("/{product_id}", response_model=ActionResponse)
def delete_product_route(
    product_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("product:delete")),
):
    service = ProductService(db)
    return service.delete_product(product_id, tenant_id=current_user.tenant_id)
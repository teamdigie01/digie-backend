from fastapi import APIRouter, Depends, status, HTTPException, Query
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional

from app.db.session import get_db
from app.models.user_model import User
from app.models.customer_model import Customer  # <-- Import Customer
from app.services.sale_service import SaleService
from app.utils.auth_util import (
    require_permissions,
    get_current_customer,
    get_optional_current_customer,
    get_optional_current_user,
)  # <-- Import customer auth
from app.schemas import sale_schema as schemas
from app.exceptions import UserValidationError

router = APIRouter(prefix="/sale", tags=["Sales"])

# ==========================================
# SALE CREATION
# ==========================================


@router.post(
    "/",
    response_model=schemas.SaleCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="1. Create a new Sale ('Open a Tab')",
)
def create_sale_route(
    data: schemas.SaleCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("sale:create")),
):
    """
    (Agent-led) Creates a new sale for a customer.
    This action logs the physical stock movement from the agent
    and creates the 'tab' (Sale record) with the full product price as the balance.
    NO PAYMENT is processed here.
    """
    service = SaleService(db)
    try:
        return service.create_sale(data=data, agent=current_user)
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# TOKEN PURCHASE (Payment)
# ==========================================


@router.get(
    "/{sale_id}/token-prices",
    response_model=List[schemas.TokenPriceOptionResponse],
    status_code=status.HTTP_200_OK,
    summary="2. Get Token Price Menu (For Agent or Customer)",
)
def get_token_prices_route(
    sale_id: UUID,
    db: Session = Depends(get_db),
    # --- 3. Use the new optional dependencies ---
    current_user: Optional[User] = Depends(get_optional_current_user),
    current_customer: Optional[Customer] = Depends(get_optional_current_customer),
):
    """
    Calculates and returns the available token purchase options (the "menu")
    for a specific PAY-GO sale.

    This endpoint is accessible by:
    1. The customer who owns the sale.
    2. An agent/staff member from the same tenant.
    """
    service = SaleService(db)
    try:
        # --- 4. Pass both to the service ---
        return service.get_token_prices(
            sale_id=sale_id,
            current_user=current_user,
            current_customer=current_customer,
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException as e:
        raise e  # Re-raise security exceptions
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/{sale_id}/purchase-token-cash",
    response_model=schemas.PurchaseTokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="3. Purchase Token (Agent-led / Cash)",
)
def purchase_token_cash_route(
    sale_id: UUID,
    data: schemas.PurchaseTokenRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("sale:payment")),
):
    """
    (Agent-led) Purchase a token for a 'pay_go' sale using Cash.
    The service calculates the price, assigns the token, and creates
    an 'unreconciled' transaction.
    """
    service = SaleService(db)
    try:
        return service.purchase_token_cash(
            sale_id=sale_id, data=data, agent=current_user
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/{sale_id}/purchase-token-mobile",
    response_model=schemas.TransactionResponse,  # Returns the pending transaction
    status_code=status.HTTP_202_ACCEPTED,  # 202 because it's 'pending'
    summary="3. Purchase Token (Customer-led / Mobile)",
)
def purchase_token_mobile_route(
    sale_id: UUID,
    data: schemas.PurchaseTokenMobileRequest,
    db: Session = Depends(get_db),
    current_customer: Customer = Depends(get_current_customer),  # <-- CUSTOMER auth
):
    """
    (Customer-led) Initiates a USSD push payment for a token.
    Creates a 'pending' transaction and triggers the payment gateway.
    The frontend must now poll the '/transactions/{id}/verify' endpoint.
    """
    service = SaleService(db)
    try:
        return service.purchase_token_mobile(
            sale_id=sale_id, data=data, customer=current_customer
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# SALE VIEWING (No Changes)
# ==========================================


@router.get(
    "/",
    response_model=List[schemas.SaleResponse],
    status_code=status.HTTP_200_OK,
    summary="Get All Sales",
)
def get_all_sales_route(
    hub_id: Optional[UUID] = Query(None, description="Filter by hub"),
    agent_id: Optional[UUID] = Query(None, description="Filter by agent"),
    customer_id: Optional[UUID] = Query(None, description="Filter by customer"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("sale:read")),
):
    service = SaleService(db)
    return service.get_sales(
        tenant_id=current_user.tenant_id,
        hub_id=hub_id,
        agent_id=agent_id,
        customer_id=customer_id,
    )


@router.get(
    "/{sale_id}",
    response_model=schemas.SaleResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a Single Sale",
)
def get_sale_by_id_route(
    sale_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("sale:read")),
):
    service = SaleService(db)
    return service.get_sale_by_id(sale_id=sale_id, tenant_id=current_user.tenant_id)

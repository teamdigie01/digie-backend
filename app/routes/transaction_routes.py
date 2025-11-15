from fastapi import APIRouter, Depends, status, HTTPException, Query
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional

from app.db.session import get_db
from app.models.user_model import User
# Import the new customer dependency
from app.utils.auth_util import require_permissions, get_current_customer
from app.services.transaction_service import TransactionService
from app.schemas import transaction_schema as schemas
from app.exceptions import UserValidationError

router = APIRouter(prefix="/transactions", tags=["Transactions & Reconciliation"])

# ==========================================
# TRANSACTION VIEWING (for Staff)
# ==========================================

@router.get(
    "/",
    response_model=List[schemas.TransactionResponse],
    status_code=status.HTTP_200_OK,
    summary="Get All Transactions"
)
def get_all_transactions_route(
    sale_id: Optional[UUID] = Query(None, description="Filter by sale ID"),
    agent_id: Optional[UUID] = Query(None, description="Filter by agent who created it"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("transaction:read")),
):
    """Get a list of all transactions, with optional filters."""
    service = TransactionService(db)
    return service.get_all_transactions(
        tenant_id=current_user.tenant_id,
        sale_id=sale_id,
        agent_id=agent_id
    )

@router.get(
    "/{transaction_id}",
    response_model=schemas.TransactionResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a Single Transaction"
)
def get_transaction_by_id_route(
    transaction_id: UUID,
    db: Session = Depends(get_db),
    # Both staff and (in the next route) customers can check a transaction
    current_user: User = Depends(get_db), # <-- Placeholder, will be one or the other
):
    """
    Get the full details for a single transaction.
    This endpoint is generic; specific auth is on other endpoints.
    For this to be secure, you'd have a complex dependency.
    For now, let's keep it simple and use the 'verify' endpoint.
    """
    # This route is less secure, we should use the verify route instead.
    # We will use the verify route for the customer polling.
    service = TransactionService(db)
    # We need to get tenant_id from the user, but which user?
    # This route is ambiguous. Let's comment it out in favor of verify.
    raise HTTPException(501, "Not implemented. Use /verify endpoint.")
    
# ==========================================
# --- NEW: PAYMENT VERIFICATION (POLLING) ---
# ==========================================
@router.get(
    "/{transaction_id}/verify",
    response_model=schemas.TransactionResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify a Pending Payment (for Polling)"
)
def verify_payment_route(
    transaction_id: UUID,
    db: Session = Depends(get_db),
    # This endpoint can be called by EITHER a logged-in customer OR
    # a logged-in agent. We need a new dependency for this.
    # For now, we will just use the customer one.
    current_customer: User = Depends(get_current_customer),
):
    """
    Checks the status of a pending transaction with the payment gateway.
    If the payment is now 'success', this endpoint will also
    fulfill the order (assign tokens, update balance).
    """
    service = TransactionService(db)
    try:
        return service.verify_payment(
            transaction_id=transaction_id,
            tenant_id=current_customer.tenant_id
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# CASH RECONCILIATION (for Staff)
# ==========================================

@router.get(
    "/unreconciled",
    response_model=List[schemas.TransactionResponse],
    status_code=status.HTTP_200_OK,
    summary="Get Unreconciled Cash Transactions"
)
def get_unreconciled_transactions_route(
    hub_id: Optional[UUID] = Query(None, description="Filter by hub"),
    agent_id: Optional[UUID] = Query(None, description="Filter by agent"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("transaction:reconcile")),
):
    """
    (Manager Only) Get a list of all 'unreconciled' cash transactions.
    """
    service = TransactionService(db)
    return service.get_transactions_to_reconcile(
        tenant_id=current_user.tenant_id,
        hub_id=hub_id,
        agent_id=agent_id
    )


@router.post(
    "/reconcile",
    response_model=schemas.ReconciliationResponse,
    status_code=status.HTTP_200_OK,
    summary="Reconcile Cash Transactions"
)
def reconcile_transactions_route(
    data: schemas.ReconciliationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("transaction:reconcile")),
):
    """
    (Manager Only) Mark a list of 'unreconciled' transactions as 'reconciled'.
    """
    service = TransactionService(db)
    try:
        return service.reconcile_transactions(data=data, manager=current_user)
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
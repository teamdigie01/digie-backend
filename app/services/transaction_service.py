from sqlalchemy.orm import Session, selectinload, joinedload
from uuid import UUID
from typing import Optional, List
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime
from fastapi import HTTPException
import requests  # <-- Import for making API calls
import logging

# Import all relevant models
from app.models.sales_model import Sale
from app.models.transaction_model import (
    Transaction,
    ReconciliationStatusEnum,
    TransactionStatusEnum,
)
from app.models.token_model import Token, TokenStatusEnum
from app.models.tenant_integrations_model import TenantIntegrations
from app.models.user_model import User

# Import schemas
from app.schemas import transaction_schema as schemas
from app.exceptions import UserValidationError

# Import security utils
from app.utils.security_util import decrypt_value


class TransactionService:
    def __init__(self, db: Session):
        self.db = db

    # --- PRIVATE HELPER: FULFILL ORDER ---
    def _fulfill_order(self, transaction: Transaction, sale: Sale) -> Optional[Token]:
        """
        Finds and assigns tokens after a payment is confirmed.
        This is the core logic that is called by verify_payment.
        """
        issued_lifetime_token = None

        # 1. Find and assign the token the customer paid for
        token_to_issue = (
            self.db.query(Token)
            .filter(
                Token.product_id == sale.product_id,
                Token.status == TokenStatusEnum.ACTIVE.value,
                Token.period_days == transaction.token_period_days,
            )
            .with_for_update()
            .first()
        )

        if not token_to_issue:
            # Critical error: Payment succeeded but no tokens are available.
            # We must raise an error to roll back the transaction.
            raise UserValidationError(
                f"No {transaction.token_period_days}-day tokens available."
            )

        # Assign the token
        token_to_issue.status = TokenStatusEnum.ASSIGNED.value
        token_to_issue.customer_id = sale.customer_id
        token_to_issue.sale_id = sale.id
        self.db.add(token_to_issue)

        # Link the transaction to the token it bought
        transaction.token_id = token_to_issue.id

        # 2. Check if the sale is now paid in full
        if sale.balance <= 0:
            # If the token they just bought *wasn't* the life-time one,
            # we must find and assign the life-time one *as well*.
            if token_to_issue.period_days != 0:
                lifetime_token = (
                    self.db.query(Token)
                    .filter(
                        Token.product_id == sale.product_id,
                        Token.status == TokenStatusEnum.ACTIVE.value,
                        Token.period_days == 0,
                    )
                    .with_for_update()
                    .first()
                )

                if not lifetime_token:
                    raise UserValidationError(
                        "Paid in full, but no life-time tokens are available."
                    )

                lifetime_token.status = TokenStatusEnum.ASSIGNED.value
                lifetime_token.customer_id = sale.customer_id
                lifetime_token.sale_id = sale.id
                self.db.add(lifetime_token)
                issued_lifetime_token = lifetime_token

        return issued_lifetime_token  # This will be None unless a life-time token was issued

    # --- NEW: VERIFY PAYMENT ---
    def verify_payment(self, transaction_id: UUID, tenant_id: UUID) -> Transaction:
        """
        Verifies a 'pending' transaction's status with PayChangu.
        If successful, it fulfills the order (assigns tokens, updates balance).
        """
        transaction = (
            self.db.query(Transaction)
            .filter_by(id=transaction_id, tenant_id=tenant_id)
            .first()
        )

        if not transaction:
            raise HTTPException(404, "Transaction not found.")

        # If it's already completed, just return it.
        if transaction.status == TransactionStatusEnum.COMPLETED:
            return transaction

        # Get the tenant's secret key
        integration = (
            self.db.query(TenantIntegrations).filter_by(tenant_id=tenant_id).first()
        )
        if not integration or not integration.payment_secret_key:
            raise UserValidationError("Tenant payment integration is not configured.")

        try:
            secret_key = decrypt_value(integration.payment_secret_key)
        except Exception:
            raise HTTPException(500, "Failed to decrypt payment key.")

        # Make the API call to PayChangu
        url = f"https://api.paychangu.com/mobile-money/payments/{transaction.id}/verify"
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {secret_key}",
        }

        try:
            response = requests.get(url, headers=headers, timeout=10)

            if response.status_code != 200:
                # Key might be wrong, or PayChangu is down
                logging.error(
                    f"PayChangu verification failed with status {response.status_code}: {response.text}"
                )
                transaction.description = "Verification failed: API error."
                transaction.status = TransactionStatusEnum.FAILED.value
                self.db.commit()
                return transaction

            # Check the response data
            data = response.json().get("data", {})

            # --- The Happy Path ---
            if data.get("status") == "success":
                try:
                    # Load the sale, locking the row for update
                    sale = (
                        self.db.query(Sale)
                        .filter_by(id=transaction.sale_id)
                        .with_for_update()
                        .first()
                    )
                    if not sale:
                        raise UserValidationError(
                            "Sale associated with this transaction not found."
                        )

                    # Update transaction
                    transaction.status = TransactionStatusEnum.COMPLETED.value

                    # Update sale balance
                    sale.balance -= transaction.amount

                    # Fulfill the order (assign tokens)
                    self._fulfill_order(transaction, sale)

                    self.db.commit()

                except Exception as e:
                    self.db.rollback()
                    logging.error(
                        f"CRITICAL: Payment {transaction.id} Succeeded but Order Fulfillment Failed: {e}"
                    )
                    # Don't change the transaction status, so we can retry
                    raise HTTPException(
                        500, f"Payment Succeeded but Order Fulfillment Failed: {e}"
                    )

            elif data.get("status") == "failed":
                transaction.status = TransactionStatusEnum.FAILED.value
                transaction.description = "Payment failed at gateway."
                self.db.commit()

            # If status is still "pending", we do nothing and just return the pending transaction.

            self.db.refresh(transaction)
            return transaction

        except requests.exceptions.RequestException as e:
            logging.error(f"PayChangu verification request failed: {e}")
            raise HTTPException(500, "Could not connect to payment gateway.")

    # --- EXISTING READ/RECONCILIATION METHODS ---

    def get_transaction_by_id(
        self, transaction_id: UUID, tenant_id: UUID
    ) -> Transaction:
        # ... (no changes) ...
        transaction = (
            self.db.query(Transaction)
            .options(
                selectinload(Transaction.sale),
                selectinload(Transaction.token),
                selectinload(Transaction.created_by),
                selectinload(Transaction.reconciled_by),
            )
            .filter(
                Transaction.id == transaction_id, Transaction.tenant_id == tenant_id
            )
            .first()
        )
        if not transaction:
            raise HTTPException(404, "Transaction not found.")
        return transaction

    def get_all_transactions(
        self,
        tenant_id: UUID,
        sale_id: Optional[UUID] = None,
        agent_id: Optional[UUID] = None,
    ) -> List[Transaction]:
        # ... (no changes) ...
        query = (
            self.db.query(Transaction)
            .filter(Transaction.tenant_id == tenant_id)
            .options(
                selectinload(Transaction.sale),
                selectinload(Transaction.token),
                selectinload(Transaction.created_by),
                selectinload(Transaction.reconciled_by),
            )
        )
        if sale_id:
            query = query.filter(Transaction.sale_id == sale_id)
        if agent_id:
            query = query.filter(Transaction.created_by_user_id == agent_id)
        return query.order_by(Transaction.created_at.desc()).all()

    def get_transactions_to_reconcile(
        self,
        tenant_id: UUID,
        hub_id: Optional[UUID] = None,
        agent_id: Optional[UUID] = None,
    ) -> List[Transaction]:
        # ... (no changes) ...
        query = (
            self.db.query(Transaction)
            .filter(
                Transaction.tenant_id == tenant_id,
                Transaction.reconciliation_status
                == ReconciliationStatusEnum.UNRECONCILED.value,
            )
            .options(
                selectinload(Transaction.sale), selectinload(Transaction.created_by)
            )
        )
        if agent_id:
            query = query.filter(Transaction.created_by_user_id == agent_id)
        if hub_id:
            query = query.join(Sale).filter(Sale.hub_id == hub_id)
        return query.order_by(Transaction.created_at.asc()).all()

    def reconcile_transactions(
        self, data: schemas.ReconciliationRequest, manager: User
    ) -> schemas.ReconciliationResponse:
        # ... (no changes) ...
        transactions = (
            self.db.query(Transaction)
            .filter(
                Transaction.id.in_(data.transaction_ids),
                Transaction.tenant_id == manager.tenant_id,
                Transaction.reconciliation_status
                == ReconciliationStatusEnum.UNRECONCILED.value,
            )
            .all()
        )

        if not transactions:
            raise HTTPException(
                404, "No unreconciled transactions found for the given IDs."
            )

        total_amount = 0.0

        try:
            for t in transactions:
                t.reconciliation_status = ReconciliationStatusEnum.RECONCILED.value
                t.reconciled_by_user_id = manager.id
                t.reconciled_at = datetime.utcnow()
                total_amount += t.amount

            self.db.commit()

            return schemas.ReconciliationResponse(
                total_reconciled=len(transactions), total_amount=total_amount
            )
        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error during reconciliation: {str(e)}")

from sqlalchemy.orm import Session, selectinload, joinedload
from uuid import UUID, uuid4
from typing import Optional, List
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime, timedelta
from fastapi import HTTPException
from sqlalchemy import func
import math
import requests  # <-- Import requests
import logging

# Import all relevant models
from app.models.sales_model import Sale, PaymentTypeEnum
from app.models.transaction_model import (
    Transaction,
    TransactionStatusEnum,
    PaymentMethodEnum,
    ReconciliationStatusEnum,
)
from app.models.token_model import Token, TokenStatusEnum
from app.models.product_model import Product
from app.models.customer_model import Customer
from app.models.user_model import User
from app.models.hub_agent import HubAgent
from app.models.agent_stock_model import AgentStock
from app.models.inventory_movement import (
    InventoryMovement,
    InventoryMovementTypeEnum,
    InventoryTransferStatusEnum,
)
from app.models.tenant_integrations_model import (
    TenantIntegrations,
    PaymentGatewayEnum,
)  # <-- Import Integrations

# Import schemas and services
from app.schemas import sale_schema as schemas
from app.exceptions import UserValidationError
from app.services.kyc_service import KYCService
from app.utils.security_util import decrypt_value  # <-- Import decrypt

# This should be in your config/settings file
PRODUCT_PAYGO_DURATION_DAYS = 365


class SaleService:
    def __init__(self, db: Session):
        self.db = db
        self.kyc_service = KYCService(db)

    # --- PRIVATE HELPER FUNCTIONS ---

    def _find_available_token(
        self, product_id: UUID, period_days: int
    ) -> Optional[Token]:
        # ... (This function is correct and remains the same) ...
        return (
            self.db.query(Token)
            .filter(
                Token.product_id == product_id,
                Token.status == TokenStatusEnum.ACTIVE.value,
                Token.period_days == period_days,
            )
            .with_for_update()
            .first()
        )

    def _assign_token(self, token: Token, customer_id: UUID, sale_id: UUID) -> Token:
        # ... (This function is correct and remains the same) ...
        token.status = TokenStatusEnum.ASSIGNED.value
        token.customer_id = customer_id
        token.sale_id = sale_id
        return token

    def _log_inventory_sale(
        self, tenant_id: UUID, product_id: UUID, agent: User
    ) -> InventoryMovement:
        # ... (This function is correct and remains the same) ...
        agent_stock = (
            self.db.query(AgentStock)
            .filter_by(agent_id=agent.id, product_id=product_id)
            .with_for_update()
            .first()
        )
        if not agent_stock or agent_stock.quantity < 1:
            raise UserValidationError("Agent has no stock for this product.")

        agent_stock.quantity -= 1

        movement = InventoryMovement(
            tenant_id=tenant_id,
            product_id=product_id,
            quantity=1,
            movement_type=InventoryMovementTypeEnum.AGENT_SALE.value,
            initiated_by_user_id=agent.id,
            confirmed_by_user_id=agent.id,
            from_agent_id=agent.id,
            transfer_status=InventoryTransferStatusEnum.COMPLETED.value,
            received_on=datetime.utcnow(),
        )
        self.db.add(movement)
        return movement

    def _calculate_token_price(
        self, product_price: float, period_days: int, remaining_balance: float
    ) -> float:
        # ... (This function is correct and remains the same) ...
        if period_days == 0:
            return remaining_balance

        daily_rate = product_price / PRODUCT_PAYGO_DURATION_DAYS
        calculated_price = math.ceil(daily_rate * period_days / 100) * 100
        return min(calculated_price, remaining_balance)

    # --- PUBLIC SERVICE METHODS ---

    def create_sale(self, data: schemas.SaleCreateRequest, agent: User):
        # ... (This function is correct and remains the same) ...

        if not self.kyc_service.is_customer_verified(data.customer_id):
            raise UserValidationError(
                "Customer must have a verified National ID to make a purchase."
            )

        agent_hub_link = self.db.query(HubAgent).filter_by(agent_id=agent.id).first()
        if not agent_hub_link:
            raise UserValidationError("Agent is not assigned to a hub.")

        product = self.db.query(Product).filter_by(id=data.product_id).first()
        if not product:
            raise UserValidationError("Product not found.")

        try:
            new_sale = Sale(
                tenant_id=agent.tenant_id,
                hub_id=agent_hub_link.hub_id,
                payment_type=data.payment_type.value,
                customer_id=data.customer_id,
                product_id=data.product_id,
                balance=product.price,
                agent_id=agent.id,
            )
            self.db.add(new_sale)

            self._log_inventory_sale(agent.tenant_id, product.id, agent)

            self.db.commit()

            self.db.refresh(new_sale)
            new_sale = (
                self.db.query(Sale)
                .options(
                    selectinload(Sale.customer),
                    selectinload(Sale.transactions),
                    selectinload(Sale.tokens),
                    selectinload(Sale.product),
                    selectinload(Sale.agent),
                )
                .get(new_sale.id)
            )

            return {"sale": new_sale, "issued_token": None}

        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error creating sale: {str(e)}")

    def get_token_prices(
        self,
        sale_id: UUID,
        current_user: Optional[User],
        current_customer: Optional[Customer],
    ) -> List[schemas.TokenPriceOptionResponse]:
        """
        Flow 2: Gets the "menu" of available tokens and their calculated prices.
        This function also enforces security.
        """

        # 1. Get the Sale and its Product
        sale = (
            self.db.query(Sale)
            .options(joinedload(Sale.product))
            .filter_by(id=sale_id)
            .first()
        )
        if not sale:
            raise HTTPException(status_code=404, detail="Sale not found.")
        if sale.balance <= 0:
            return []  # Sale is already paid off

        # --- 2. SECURITY CHECK ---
        is_authorized = False
        if current_user:  # Check if a staff member is logged in
            # An agent/admin can see any sale in their tenant
            if sale.tenant_id == current_user.tenant_id:
                is_authorized = True

        elif current_customer:  # Check if a customer is logged in
            # A customer can ONLY see their own sale
            if sale.customer_id == current_customer.id:
                is_authorized = True

        if not is_authorized:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to view these details.",
            )
        # --- END SECURITY CHECK ---

        # 3. Get all unique token periods available for this product
        available_periods_query = (
            self.db.query(Token.period_days)
            .filter(
                Token.product_id == sale.product_id,
                Token.status == TokenStatusEnum.ACTIVE.value,
            )
            .distinct()
        )

        options = []
        for (period_days,) in available_periods_query:
            if period_days == 0:
                # "Life-Time" token is always the full remaining balance
                options.append(
                    {
                        "period_days": 0,
                        "price": sale.balance,
                        "description": "Life-Time (Pay Off)",
                    }
                )
            else:
                # Calculate the price for this period
                price = self._calculate_token_price(
                    product_price=sale.product.price,
                    period_days=period_days,
                    remaining_balance=sale.balance,
                )
                options.append(
                    {
                        "period_days": period_days,
                        "price": price,
                        "description": f"{period_days}-Day Token",
                    }
                )

        return sorted(options, key=lambda x: x["period_days"])

    def purchase_token_cash(
        self, sale_id: UUID, data: schemas.PurchaseTokenRequest, agent: User
    ):
        """
        Handles AGENT-LED payments (e.g., cash).
        """
        try:
            sale = (
                self.db.query(Sale)
                .options(joinedload(Sale.product))
                .filter_by(id=sale_id, tenant_id=agent.tenant_id)
                .with_for_update()
                .first()
            )

            if not sale:
                raise UserValidationError("Sale not found.")
            if sale.balance <= 0:
                raise UserValidationError("This sale is already paid in full.")

            token_to_issue = self._find_available_token(
                sale.product_id, data.token_period_days
            )
            if not token_to_issue:
                raise UserValidationError(
                    f"No {data.token_period_days}-day tokens are available."
                )

            payment_amount = self._calculate_token_price(
                product_price=sale.product.price,
                period_days=data.token_period_days,
                remaining_balance=sale.balance,
            )

            issued_lifetime_token = None

            self._assign_token(token_to_issue, sale.customer_id, sale.id)
            self.db.add(token_to_issue)

            sale.balance -= payment_amount

            new_transaction = Transaction(
                tenant_id=agent.tenant_id,
                sale_id=sale.id,
                amount=payment_amount,
                status=TransactionStatusEnum.COMPLETED.value,  # Cash is instant
                payment_method=data.payment_method.value,
                created_by_user_id=agent.id,
                token_id=token_to_issue.id,
                token_period_days=data.token_period_days,
                reconciliation_status=(
                    ReconciliationStatusEnum.UNRECONCILED.value
                    if data.payment_method == PaymentMethodEnum.CASH
                    else ReconciliationStatusEnum.NOT_APPLICABLE.value
                ),
            )
            self.db.add(new_transaction)

            if sale.balance <= 0 and data.token_period_days != 0:
                lifetime_token = self._find_available_token(
                    sale.product_id, period_days=0
                )
                if not lifetime_token:
                    raise UserValidationError(
                        "Paid in full, but no life-time tokens. Payment cancelled."
                    )

                issued_lifetime_token = self._assign_token(
                    lifetime_token, sale.customer_id, sale.id
                )
                self.db.add(issued_lifetime_token)

            self.db.commit()

            self.db.refresh(new_transaction)
            self.db.refresh(sale)

            return {
                "transaction": new_transaction,
                "issued_token": token_to_issue,
                "sale_balance": sale.balance,
                "issued_lifetime_token": issued_lifetime_token,
            }

        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error purchasing token: {str(e)}")

    # --- NEW FUNCTION FOR MOBILE PAYMENTS ---
    def purchase_token_mobile(
        self,
        sale_id: UUID,
        data: schemas.PurchaseTokenMobileRequest,
        customer: Customer,
    ) -> Transaction:
        """
        Flow 2: Initiates a USSD push payment.
        Creates a 'pending' transaction.
        """
        try:
            sale = (
                self.db.query(Sale)
                .options(joinedload(Sale.product))
                .filter_by(id=sale_id, customer_id=customer.id)
                .first()
            )

            if not sale:
                raise UserValidationError("Sale not found for this customer.")
            if sale.balance <= 0:
                raise UserValidationError("This sale is already paid in full.")

            # 1. Get Price
            payment_amount = self._calculate_token_price(
                product_price=sale.product.price,
                period_days=data.token_period_days,
                remaining_balance=sale.balance,
            )

            # 2. Create 'pending' Transaction
            new_transaction = Transaction(
                tenant_id=customer.tenant_id,
                sale_id=sale.id,
                amount=payment_amount,
                status=TransactionStatusEnum.PENDING.value,
                payment_method=(
                    PaymentMethodEnum.AIRTEL_MONEY
                    if "airtel" in data.mobile_money_operator_ref_id
                    else PaymentMethodEnum.TNM_MPAMBA
                ),
                created_by_user_id=None,  # System/Customer initiated
                token_period_days=data.token_period_days,  # Store the intent
                reconciliation_status=ReconciliationStatusEnum.NOT_APPLICABLE.value,
            )
            self.db.add(new_transaction)
            self.db.flush()  # Need the new_transaction.id

            # 3. Get Tenant's PayChangu Key
            integration = (
                self.db.query(TenantIntegrations)
                .filter_by(tenant_id=customer.tenant_id)
                .first()
            )
            if not integration or not integration.payment_secret_key:
                raise UserValidationError(
                    "Tenant payment integration is not configured."
                )

            secret_key = decrypt_value(integration.payment_secret_key)

            phone_number = data.mobile_phone
            if phone_number.startswith("0"):
                phone_number = phone_number[1:] 
            elif phone_number.startswith("265"):
                phone_number = phone_number[3:] 
            
            if len(phone_number) != 9:
                raise UserValidationError(f"Invalid phone number format: {data.mobile_phone}. Must be 9 digits.")

            # 4. Call PayChangu API
            url = "https://api.paychangu.com/mobile-money/payments/initialize"
            payload = {
                "mobile_money_operator_ref_id": data.mobile_money_operator_ref_id,
                "mobile": phone_number,
                "email": customer.email,
                "first_name": customer.first_name,
                "last_name": customer.last_name,
                "amount": str(payment_amount),
                "charge_id": str(new_transaction.id),  # Send our DB id as the charge_id
            }
            headers = {
                "accept": "application/json",
                "content-type": "application/json",
                "Authorization": f"Bearer {secret_key}",
            }

            response = requests.post(url, json=payload, headers=headers)
            print(response.text)

            if response.status_code != 200:
                raise UserValidationError(f"Payment gateway error: {response.text}")

            pay_data = response.json().get("data", {})
            gateway_ref = pay_data.get("trans_id")

            # 5. Save the gateway's reference ID
            if gateway_ref:
                new_transaction.gateway_reference_id = gateway_ref
            else:
                raise UserValidationError(
                    "Payment gateway did not return a transaction ID."
                )

            self.db.commit()
            self.db.refresh(new_transaction)
            return new_transaction

        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error initiating payment: {str(e)}")

    def get_sales(
        self,
        tenant_id: UUID,
        hub_id: Optional[UUID] = None,
        agent_id: Optional[UUID] = None,
        customer_id: Optional[UUID] = None,
    ):
        # ... (This function is correct and remains the same) ...
        query = (
            self.db.query(Sale)
            .filter(Sale.tenant_id == tenant_id)
            .options(
                selectinload(Sale.customer).selectinload(Customer.kyc_docs),
                selectinload(Sale.transactions),
                selectinload(Sale.tokens),
                selectinload(Sale.product),
                selectinload(Sale.agent),
            )
        )
        if hub_id:
            query = query.filter(Sale.hub_id == hub_id)
        if customer_id:
            query = query.filter(Sale.customer_id == customer_id)
        if agent_id:
            query = query.filter(Sale.agent_id == agent_id)

        return query.order_by(Sale.created_at.desc()).all()

    def get_sale_by_id(self, sale_id: UUID, tenant_id: UUID):
        # ... (This function is correct and remains the same) ...
        sale = (
            self.db.query(Sale)
            .options(
                selectinload(Sale.customer).selectinload(Customer.kyc_docs),
                selectinload(Sale.transactions),
                selectinload(Sale.tokens),
                selectinload(Sale.product),
                selectinload(Sale.agent),
            )
            .filter(Sale.id == sale_id, Sale.tenant_id == tenant_id)
            .first()
        )
        if not sale:
            raise HTTPException(404, "Sale not found.")
        return sale

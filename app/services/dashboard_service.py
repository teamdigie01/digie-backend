from sqlalchemy.orm import Session, selectinload, joinedload
from uuid import UUID
from sqlalchemy import func, case
from datetime import datetime, timedelta

from app.models.user_model import User
from app.models.customer_model import Customer
from app.models.tenant_model import Tenant
from app.models.hub_model import Hub
from app.models.hub_agent import HubAgent
from app.models.sales_model import Sale
from app.models.transaction_model import (
    Transaction,
    ReconciliationStatusEnum,
    TransactionStatusEnum,
)
from app.models.product_model import Product
from app.models.token_model import Token, TokenStatusEnum
from app.models.inventory_model import Inventory
from app.models.hub_product import HubProducts
from app.models.agent_stock_model import AgentStock
from app.models.inventory_movement import (
    InventoryMovement,
    InventoryMovementTypeEnum,
    InventoryTransferStatusEnum,
)
from app.models.log_model import Log
from app.models.subscription_model import Subscription, SubscriptionStatusEnum
from app.models.tenant_subscription_plan import TenantSubscriptionPlan, BillingCycleEnum

from app.schemas import dashboard_schema as schemas
from app.exceptions import UserValidationError
from app.services.inventory_service import InventoryService


class DashboardService:
    def __init__(self, db: Session):
        self.db = db

    # ===================================================================
    # --- MAIN ROUTING FUNCTION ---
    # ===================================================================
    def get_dashboard_data(self, current_user: User) -> dict:
        """
        Main router function to get dashboard data based on user role.
        """
        role_name = current_user.role.name if current_user.role else None
        tenant_id = current_user.tenant_id

        # --- 👑 Super Admin (Platform Owner) ---
        if role_name in ["super_admin", "admin"] and tenant_id is None:
            return self._get_super_admin_dashboard()

        # --- 🏢 Tenant Admin (Customer) ---
        if (
            role_name in ["tenant_super_admin", "tenant_admin"]
            and tenant_id is not None
        ):
            return self._get_tenant_admin_dashboard(tenant_id)

        # --- 🧑‍💼 Agent (Hub Manager or Standard Agent) ---
        if role_name == "agent" or current_user.is_agent:
            managed_hub = (
                self.db.query(Hub).filter(Hub.manager_id == current_user.id).first()
            )
            if managed_hub:
                # --- 👩‍💼 This agent IS a Hub Manager ---
                return self._get_hub_manager_dashboard(current_user, managed_hub)
            else:
                # --- 🧑‍💼 This is a standard Agent ---
                return self._get_agent_dashboard(current_user)

        # Fallback for other user types
        return {"message": "Dashboard not configured for this role."}

    # ===================================================================
    # --- PRIVATE HELPERS FOR EACH ROLE ---
    # ===================================================================

    def _get_super_admin_dashboard(self) -> schemas.SuperAdminDashboardResponse:
        total_tenants = self.db.query(Tenant).count()

        active_subscriptions = (
            self.db.query(Subscription)
            .filter(Subscription.status == SubscriptionStatusEnum.ACTIVE)
            .count()
        )

        monthly_revenue = (
            self.db.query(func.sum(TenantSubscriptionPlan.price))
            .join(Subscription, Subscription.plan_id == TenantSubscriptionPlan.id)
            .filter(
                Subscription.status == SubscriptionStatusEnum.ACTIVE,
                TenantSubscriptionPlan.billing_cycle == BillingCycleEnum.MONTHLY,
            )
            .scalar()
            or 0.0
        )

        yearly_revenue = (
            self.db.query(func.sum(TenantSubscriptionPlan.price))
            .join(Subscription, Subscription.plan_id == TenantSubscriptionPlan.id)
            .filter(
                Subscription.status == SubscriptionStatusEnum.ACTIVE,
                TenantSubscriptionPlan.billing_cycle == BillingCycleEnum.YEARLY,
            )
            .scalar()
            or 0.0
        )

        total_mrr = monthly_revenue + (yearly_revenue / 12)

        # --- Chart Data ---
        plan_dist_query = (
            self.db.query(TenantSubscriptionPlan.name, func.count(Subscription.id))
            .join(Subscription, Subscription.plan_id == TenantSubscriptionPlan.id)
            .group_by(TenantSubscriptionPlan.name)
            .all()
        )
        plan_distribution = [
            {"level": name, "value": count} for name, count in plan_dist_query
        ]

        log_level_query = (
            self.db.query(Log.level, func.count(Log.id)).group_by(Log.level).all()
        )

        log_level_dict = dict(log_level_query)
        errors = log_level_dict.get("ERROR", log_level_dict.get("error", 0))
        log_levels = [
            {"level": level, "value": count} for level, count in log_level_dict.items()
        ]

        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        signups_query = (
            self.db.query(func.date(Tenant.created_at), func.count(Tenant.id))
            .filter(Tenant.created_at >= thirty_days_ago)
            .group_by(func.date(Tenant.created_at))
            .order_by(func.date(Tenant.created_at))
            .all()
        )
        tenant_signups = [
            {"level": str(date), "value": count} for date, count in signups_query
        ]

        # --- Actionable List ---
        tenants = (
            self.db.query(Tenant)
            .options(selectinload(Tenant.hubs), selectinload(Tenant.users))
            .all()
        )

        tenant_list = []
        for tenant in tenants:
            sales_val = (
                self.db.query(func.sum(Transaction.amount))
                .filter(
                    Transaction.tenant_id == tenant.id,
                    Transaction.status == TransactionStatusEnum.COMPLETED.value,
                )
                .scalar()
                or 0.0
            )

            tenant_list.append(
                {
                    "tenant_id": tenant.id,
                    "tenant_name": tenant.name,
                    "total_hubs": len(tenant.hubs),
                    "total_agents": sum(1 for u in tenant.users if u.is_agent),
                    "total_sales_value": sales_val,
                    "is_active": tenant.is_active,
                }
            )

        return schemas.SuperAdminDashboardResponse(
            total_tenants=total_tenants,
            active_subscriptions=active_subscriptions,
            monthly_revenue=total_mrr,
            total_errors=errors,
            tenant_performance_list=tenant_list,
            subscription_plan_distribution=plan_distribution,
            system_log_levels=log_levels,
            tenant_signups_over_time=tenant_signups,
        )

    def _get_tenant_admin_dashboard(
        self, tenant_id: UUID
    ) -> schemas.TenantAdminDashboardResponse:
        total_hubs = self.db.query(Hub).filter(Hub.tenant_id == tenant_id).count()
        total_agents = (
            self.db.query(User)
            .filter(User.tenant_id == tenant_id, User.is_agent == True)
            .count()
        )
        total_customers = (
            self.db.query(Customer).filter(Customer.tenant_id == tenant_id).count()
        )

        # --- THIS IS THE FIX ---
        # Use the .value property to send the correct lowercase string
        total_unreconciled_cash = (
            self.db.query(func.sum(Transaction.amount))
            .filter(
                Transaction.tenant_id == tenant_id,
                Transaction.reconciliation_status
                == ReconciliationStatusEnum.UNRECONCILED.value,
            )
            .scalar()
            or 0.0
        )

        # --- Stock Distribution Chart ---
        main_warehouse = (
            self.db.query(func.sum(Inventory.quantity))
            .filter(Inventory.tenant_id == tenant_id)
            .scalar()
            or 0
        )
        in_hubs = (
            self.db.query(func.sum(HubProducts.quantity))
            .filter(HubProducts.tenant_id == tenant_id)
            .scalar()
            or 0
        )
        with_agents = (
            self.db.query(func.sum(AgentStock.quantity))
            .filter(AgentStock.tenant_id == tenant_id)
            .scalar()
            or 0
        )
        in_transit = (
            self.db.query(InventoryMovement)
            .filter(
                InventoryMovement.tenant_id == tenant_id,
                InventoryMovement.transfer_status
                == InventoryTransferStatusEnum.IN_TRANSIT.value,
            )
            .count()
        )

        stock_dist = [
            schemas.StockDistribution(level="Main Warehouse", value=main_warehouse),
            schemas.StockDistribution(level="In Hubs", value=in_hubs),
            schemas.StockDistribution(level="With Agents", value=with_agents),
            schemas.StockDistribution(level="In Transit", value=in_transit),
        ]

        # --- Hub Performance List ---
        hubs = (
            self.db.query(Hub)
            .options(selectinload(Hub.manager), selectinload(Hub.hub_agents))
            .filter(Hub.tenant_id == tenant_id)
            .all()
        )

        hub_list = []
        for hub in hubs:
            sales_val = (
                self.db.query(func.sum(Transaction.amount))
                .join(Sale)
                .filter(
                    Sale.hub_id == hub.id,
                    Transaction.status == TransactionStatusEnum.COMPLETED.value,
                )
                .scalar()
                or 0.0
            )

            unreconciled = (
                self.db.query(func.sum(Transaction.amount))
                .join(Sale)
                .filter(
                    Sale.hub_id == hub.id,
                    Transaction.reconciliation_status
                    == ReconciliationStatusEnum.UNRECONCILED.value,
                )
                .scalar()
                or 0.0
            )

            hub_list.append(
                {
                    "hub_id": hub.id,
                    "hub_name": hub.hub_name,
                    "manager_name": (
                        f"{hub.manager.first_name} {hub.manager.last_name}"
                        if hub.manager
                        else "N/A"
                    ),
                    "total_agents": len(hub.hub_agents),
                    "total_sales": sales_val,
                    "unreconciled_cash": unreconciled,
                }
            )

        return schemas.TenantAdminDashboardResponse(
            total_hubs=total_hubs,
            total_agents=total_agents,
            total_customers=total_customers,
            total_unreconciled_cash=total_unreconciled_cash,
            hub_performance_list=hub_list,
            stock_distribution_chart=stock_dist,
        )

    def _get_hub_manager_dashboard(
        self, manager: User, hub: Hub
    ) -> schemas.HubManagerDashboardResponse:

        # --- 1. Get Key Stats (The 4 numbers) ---

        total_agents = self.db.query(HubAgent).filter(HubAgent.hub_id == hub.id).count()

        total_customers = (
            self.db.query(Customer).filter(Customer.hub_id == hub.id).count()
        )

        total_stock_in_transit = (
            self.db.query(InventoryMovement)
            .filter(
                InventoryMovement.to_hub_id == hub.id,
                InventoryMovement.transfer_status
                == InventoryTransferStatusEnum.IN_TRANSIT.value,
            )
            .count()
        )

        total_unreconciled_cash = (
            self.db.query(func.sum(Transaction.amount))
            .join(HubAgent, HubAgent.agent_id == Transaction.created_by_user_id)
            .filter(
                HubAgent.hub_id == hub.id,
                Transaction.reconciliation_status
                == ReconciliationStatusEnum.UNRECONCILED.value,
            )
            .scalar()
            or 0.0
        )

        # --- 2. Get Lists (For charts and "to-do" lists) ---

        # List 1: In-Transit Stock (for confirmation)
        in_transit_q = (
            self.db.query(InventoryMovement)
            .options(
                joinedload(InventoryMovement.product),
                joinedload(InventoryMovement.from_hub),
            )
            .filter(
                InventoryMovement.to_hub_id == hub.id,
                InventoryMovement.transfer_status
                == InventoryTransferStatusEnum.IN_TRANSIT.value,
            )
            .all()
        )
        in_transit_list = []
        for m in in_transit_q:
            from_loc = (
                "Main Warehouse"
                if m.from_main_warehouse
                else (m.from_hub.hub_name if m.from_hub else "N/A")
            )
            in_transit_list.append(
                {
                    "movement_id": m.id,
                    "product_name": m.product.name,
                    "quantity": m.quantity,
                    "from_location": from_loc,
                    "transferred_on": m.transferred_on,
                }
            )

        # List 2: Agent Reconciliation (for cash-up)
        agent_recon_q = (
            self.db.query(
                User.id, User.first_name, User.last_name, func.sum(Transaction.amount)
            )
            .join(HubAgent, HubAgent.agent_id == User.id)
            .join(Transaction, Transaction.created_by_user_id == User.id)
            .filter(
                HubAgent.hub_id == hub.id,
                Transaction.reconciliation_status
                == ReconciliationStatusEnum.UNRECONCILED.value,
            )
            .group_by(User.id, User.first_name, User.last_name)
            .all()
        )
        agent_recon_list = [
            {
                "agent_id": id,
                "agent_name": f"{first} {last}",
                "unreconciled_cash": amount,
            }
            for id, first, last, amount in agent_recon_q
        ]

        # Chart Data: Agent Sales Performance
        agent_sales_q = (
            self.db.query(User.first_name, User.last_name, func.sum(Transaction.amount))
            .join(HubAgent, HubAgent.agent_id == User.id)
            .join(Transaction, Transaction.created_by_user_id == User.id)
            .filter(
                HubAgent.hub_id == hub.id,
                Transaction.status == TransactionStatusEnum.COMPLETED.value,
            )
            .group_by(User.id, User.first_name, User.last_name)
            .all()
        )
        agent_sales_chart = [
            {"level": f"{first} {last}", "value": amount}
            for first, last, amount in agent_sales_q
        ]

        # --- 3. Build and return the response ---
        return schemas.HubManagerDashboardResponse(
            hub_name=hub.hub_name,
            # Stats
            total_agents=total_agents,
            total_customers=total_customers,
            total_stock_in_transit=total_stock_in_transit,
            total_unreconciled_cash=total_unreconciled_cash,
            # Lists
            in_transit_stock_list=in_transit_list,
            agent_reconciliation_list=agent_recon_list,
            agent_sales_performance_chart=agent_sales_chart,
        )

    def _get_agent_dashboard(self, agent: User) -> schemas.AgentDashboardResponse:

        # --- 1. Get Stock List ---
        # We re-use the logic from InventoryService to get the detailed list
        inv_service = InventoryService(self.db)
        my_stock_list = inv_service.get_all_agent_stock(
            tenant_id=agent.tenant_id, agent_id=agent.id
        )

        # --- 2. Get Customer Count ---
        my_customers_count = (
            self.db.query(Customer).filter(Customer.added_by_id == agent.id).count()
        )

        # --- 3. Get Unreconciled Cash ---
        my_unreconciled_cash = (
            self.db.query(func.sum(Transaction.amount))
            .filter(
                Transaction.created_by_user_id == agent.id,
                Transaction.reconciliation_status
                == ReconciliationStatusEnum.UNRECONCILED.value,
            )
            .scalar()
            or 0.0
        )

        # --- 4. Get Customers with Balance List ---
        customers_with_balance_query = (
            self.db.query(
                Customer.id,
                Customer.first_name,
                Customer.last_name,
                Customer.phone,
                Sale.balance,
            )
            .join(Sale, Sale.customer_id == Customer.id)
            .filter(
                Customer.added_by_id == agent.id,  # My customers
                Sale.balance > 0,  # Who still owe money
            )
            .distinct()
            .all()
        )

        customer_balance_list = [
            {
                "customer_id": id,
                "customer_name": f"{first} {last}",
                "phone": phone,
                "remaining_balance": balance,
            }
            for id, first, last, phone, balance in customers_with_balance_query
        ]

        return schemas.AgentDashboardResponse(
            # The 4 key stats:
            my_unreconciled_cash=my_unreconciled_cash,
            my_total_customers=my_customers_count,
            my_stock_item_count=len(my_stock_list),
            my_customers_with_balance_count=len(customer_balance_list),
            # The 2 arrays for plotting:
            my_stock_list=my_stock_list,
            my_customers_with_balance_list=customer_balance_list,
        )

    def get_customer_dashboard(
        self, customer: Customer
    ) -> schemas.CustomerDashboardResponse:

        # --- 1. Get KPIs ---

        # Get total amount paid
        total_amount_paid = (
            self.db.query(func.sum(Transaction.amount))
            .join(Sale)
            .filter(
                Sale.customer_id == customer.id,
                Transaction.status == TransactionStatusEnum.COMPLETED.value,
            )
            .scalar()
            or 0.0
        )

        # Get total balance remaining
        cumulative_balance_remaining = (
            self.db.query(func.sum(Sale.balance))
            .filter(Sale.customer_id == customer.id, Sale.balance > 0)
            .scalar()
            or 0.0
        )

        # Calculate total cost and progress
        total_product_cost = total_amount_paid + cumulative_balance_remaining
        progress_percentage = 0.0
        if total_product_cost > 0:
            progress_percentage = (total_amount_paid / total_product_cost) * 100

        # --- 2. Get Lists ---

        # List 1: Active Payment Plans
        active_plans_query = (
            self.db.query(Sale)
            .options(
                selectinload(Sale.product), 
                selectinload(Sale.tokens),  
            )
            .filter(Sale.customer_id == customer.id, Sale.balance > 0)
            .order_by(Sale.created_at.desc())
            .all()
        )

        # Manually build the rich response
        active_plans_list = []
        for sale in active_plans_query:
            if not sale.product:
                continue  # Skip if product was deleted

            tokens_list = [
                schemas.ActivePlanTokenResponse(
                    token_value=t.token_value,
                    period_days=t.period_days,  
                    status=t.status,
                )
                for t in sale.tokens
            ]

            active_plans_list.append(
                schemas.ActivePlanResponse(
                    sale_id=sale.id,
                    product_name=sale.product.name,
                    remaining_balance=sale.balance,
                    total_cost=sale.product.price,  
                    bought_on=sale.created_at,  
                    tokens_purchased=tokens_list,  
                )
            )

        # List 2: Recent Token Purchases
        recent_tokens_query = (
            self.db.query(
                Product.name,
                Token.period_days,
                Transaction.created_at,
                Transaction.amount, 
            )
            .join(Token, Token.id == Transaction.token_id)
            .join(Sale, Sale.id == Transaction.sale_id)
            .join(Product, Product.id == Sale.product_id)
            .filter(Sale.customer_id == customer.id, Transaction.token_id != None)
            .order_by(Transaction.created_at.desc())
            .limit(20)
            .all()
        )

        recent_tokens_list = []
        for prod_name, period_days, bought_on, amount in recent_tokens_query:
            expires_on = None
            if period_days > 0:
                expires_on = bought_on + timedelta(days=period_days)

            recent_tokens_list.append(
                schemas.RecentTokenPurchaseResponse(
                    product_name=prod_name,
                    token_duration_days=period_days,
                    bought_on=bought_on,
                    expires_on=expires_on,
                    cost=amount, 
                )
            )

        # --- 3. Build and Return Response ---
        return schemas.CustomerDashboardResponse(
            cumulative_balance_remaining=cumulative_balance_remaining,
            total_amount_paid=total_amount_paid,
            total_product_cost=total_product_cost,
            progress_percentage=round(progress_percentage, 2),
            active_payment_plans=active_plans_list,
            recent_token_purchases=recent_tokens_list,
        )

from pydantic import BaseModel, ConfigDict, EmailStr, Field
from uuid import UUID
from typing import Optional, List
from datetime import datetime
from app.schemas.inventory_schema import AgentStockResponse
from app.schemas.sale_schema import SaleResponse, TokenResponse, TransactionResponse

# ==========================================
# Re-usable Component Schemas
# ==========================================


class ChartDataItem(BaseModel):
    """A generic data point for plotting charts on the frontend."""

    level: str  # e.g., "Mzuzu Hub", "error", "2025-11-06"
    value: float  # e.g., 500000, 75, 10


class InTransitStockItem(BaseModel):
    """Minimal info about stock that is on its way."""

    movement_id: UUID
    product_name: str
    quantity: int
    from_location: str  # e.g., "Main Warehouse" or "Lilongwe Hub"
    transferred_on: Optional[datetime] = None


class AgentReconciliationItem(BaseModel):
    """A manager's to-do list: who to collect cash from."""

    agent_id: UUID
    agent_name: str
    unreconciled_cash: float


# ==========================================
# 👑 SUPER ADMIN Dashboard
# ==========================================
class TenantPerformanceItem(BaseModel):
    """High-level stats for one tenant."""

    tenant_id: UUID
    tenant_name: str
    total_hubs: int
    total_agents: int
    total_sales_value: float
    is_active: bool


class SuperAdminDashboardResponse(BaseModel):
    total_tenants: int
    active_subscriptions: int
    monthly_revenue: float  # From subscriptions
    total_errors: int
    tenant_performance_list: List[TenantPerformanceItem]
    subscription_plan_distribution: List[ChartDataItem]  
    system_log_levels: List[ChartDataItem]  
    tenant_signups_over_time: List[ChartDataItem]  


# ==========================================
# 🏢 TENANT ADMIN Dashboard
# ==========================================
class HubPerformanceItem(BaseModel):
    """High-level stats for one hub."""

    hub_id: UUID
    hub_name: str
    manager_name: Optional[str] = None
    total_agents: int
    total_sales: float
    unreconciled_cash: float


class StockDistribution(BaseModel):
    level: str  # "Main Warehouse", "In Hubs", "With Agents", "In Transit"
    value: int  # Total quantity


class TenantAdminDashboardResponse(BaseModel):
    total_hubs: int
    total_agents: int
    total_customers: int
    total_unreconciled_cash: float  # Critical KPI
    hub_performance_list: List[HubPerformanceItem]
    stock_distribution_chart: List[StockDistribution]  


# ==========================================
# 👩‍💼 HUB MANAGER Dashboard
# ==========================================
class HubManagerDashboardResponse(BaseModel):
    hub_name: str
    total_agents: int
    total_customers: int
    total_stock_in_transit: int
    total_unreconciled_cash: float

    # "To-Do List 1": Confirm these deliveries
    in_transit_stock_list: List[InTransitStockItem]
    # "To-Do List 2": Reconcile this cash
    agent_reconciliation_list: List[AgentReconciliationItem]
    agent_sales_performance_chart: List[ChartDataItem]


# ==========================================
# 🧑‍💼 AGENT Dashboard
# ==========================================
class CustomerBalanceItem(BaseModel):
    """A customer who still owes money."""

    customer_id: UUID
    customer_name: str
    phone: str
    remaining_balance: float


class AgentDashboardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    my_unreconciled_cash: float
    my_total_customers: int
    my_stock_item_count: int
    my_customers_with_balance_count: int
    my_stock_list: List[AgentStockResponse]
    my_customers_with_balance_list: List[CustomerBalanceItem]


# ==========================================
# 👤 CUSTOMER Dashboard
# ==========================================
class ActivePlanTokenResponse(BaseModel):
    """A minimal token a customer has purchased for a plan."""
    model_config = ConfigDict(from_attributes=True)
    token_value: str
    token_duration_days: int = Field(..., alias="period_days")
    status: str

class ActivePlanResponse(BaseModel):
    """A single product plan that is not yet paid off."""
    model_config = ConfigDict(from_attributes=True)
    
    sale_id: UUID
    product_name: str
    remaining_balance: float
    
    # --- NEW FIELDS ---
    total_cost: float 
    bought_on: datetime 
    tokens_purchased: List[ActivePlanTokenResponse] 
class RecentTokenPurchaseResponse(BaseModel):
    """Details of a single token purchase."""
    model_config = ConfigDict(from_attributes=True)
    
    product_name: str
    token_duration_days: int
    bought_on: datetime
    expires_on: Optional[datetime] = None
    cost: float # The amount from the Transaction

class CustomerDashboardResponse(BaseModel):
    """Data for a logged-in Customer."""
    model_config = ConfigDict(from_attributes=True)
    
    # ---  KPIs ---
    cumulative_balance_remaining: float
    total_amount_paid: float
    total_product_cost: float
    progress_percentage: float

    # --- 2 Lists ---
    active_payment_plans: List[ActivePlanResponse]
    recent_token_purchases: List[RecentTokenPurchaseResponse]

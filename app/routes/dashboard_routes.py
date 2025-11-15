from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional, Union

from app.db.session import get_db
from app.models.user_model import User
from app.models.customer_model import Customer
from app.services.dashboard_service import DashboardService
from app.utils.auth_util import get_current_user, get_current_customer
from app.schemas import dashboard_schema as schemas

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

StaffDashboardResponse = Union[
    schemas.SuperAdminDashboardResponse,
    schemas.TenantAdminDashboardResponse,
    schemas.HubManagerDashboardResponse,
    schemas.AgentDashboardResponse,
    dict,
]


@router.get(
    "/", status_code=status.HTTP_200_OK, summary="Get Staff Dashboard (Role-based)"
)
def get_staff_dashboard_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns the correct dashboard data based on the
    logged-in staff member's role (Super Admin, Tenant Admin, etc.).
    """
    service = DashboardService(db)
    return service.get_dashboard_data(current_user=current_user)


@router.get(
    "/customer", status_code=status.HTTP_200_OK, summary="Get Customer Dashboard"
)
def get_customer_dashboard_route(
    db: Session = Depends(get_db),
    current_customer: Customer = Depends(get_current_customer),
):
    """
    Gets the dashboard for the currently logged-in customer.
    """
    service = DashboardService(db)
    return service.get_customer_dashboard(customer=current_customer)

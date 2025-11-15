from fastapi import (
    APIRouter,
    Depends,
    status,
    HTTPException,
    Query,
    File,
    Form,
    UploadFile,
    BackgroundTasks,
)
from datetime import datetime
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional

from app.db.session import get_db
from app.models.user_model import User
from app.models.kyc_model import KYCDocumentTypeEnum, KYCStatusEnum
from app.services.customer_service import CustomerService
from app.utils.auth_util import require_permissions
from app.schemas import customer_schema as schemas
from app.exceptions import UserValidationError

router = APIRouter(prefix="/customer", tags=["Customer Management"])


@router.post(
    "/",
    response_model=schemas.CustomerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new customer with a verified National ID",
)
def create_customer_route(
    background_tasks: BackgroundTasks,
    first_name: str = Form(...),
    last_name: str = Form(...),
    phone: str = Form(...),
    email: Optional[str] = Form(None),
    address: Optional[str] = Form(None),
    nat_id_number: str = Form(..., description="The customer's National ID number"),
    nat_id_issue_date: Optional[datetime] = Form(
        None, description="National ID Issue Date (e.g., YYYY-MM-DD)"
    ),
    nat_id_expiry_date: Optional[datetime] = Form(
        None, description="National ID Expiry Date (e.g., YYYY-MM-DD)"
    ),
    nat_id_front: UploadFile = File(..., description="Front image of the National ID"),
    nat_id_back: UploadFile = File(..., description="Back image of the National ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("customer:create")),
):
    """
    Register a new customer (agent-led).
    A plain-text password and unique account_number will be auto-generated.
    If an email is provided, credentials will be sent in the background.
    Requires a verified National ID to be uploaded at creation.
    """
    service = CustomerService(db)

    try:
        new_customer = service.create_customer(
            background_tasks=background_tasks,
            tenant_id=current_user.tenant_id,
            added_by_agent=current_user,
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            address=address,
            nat_id_number=nat_id_number,
            nat_id_issue_date=nat_id_issue_date,
            nat_id_expiry_date=nat_id_expiry_date,
            nat_id_front=nat_id_front,
            nat_id_back=nat_id_back,
        )
        return new_customer
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/",
    response_model=List[schemas.CustomerResponse],
    status_code=status.HTTP_200_OK,
    summary="Get customers with filters",
)
def get_customers_route(
    hub_id: Optional[UUID] = Query(None, description="Filter by a specific hub ID"),
    agent_id: Optional[UUID] = Query(
        None, description="Filter by the agent who added the customer"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("customer:read")),
):
    """
    Get a list of all customers for the tenant.
    Can be filtered by the hub they are assigned to, or the agent who added them.
    """
    service = CustomerService(db)
    return service.get_customers(
        tenant_id=current_user.tenant_id, hub_id=hub_id, agent_id=agent_id
    )


@router.put(
    "/{customer_id}",
    response_model=schemas.CustomerResponse,
    status_code=status.HTTP_200_OK,
    summary="Update customer details",
)
def update_customer_details_route(
    customer_id: UUID,
    data: schemas.CustomerUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("customer:update")),
):
    """Update a customer's basic details (name, email, phone, address)."""
    service = CustomerService(db)
    try:
        return service.update_customer_details(
            customer_id=customer_id, tenant_id=current_user.tenant_id, data=data
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch(
    "/{customer_id}/status",
    response_model=schemas.CustomerResponse,
    status_code=status.HTTP_200_OK,
    summary="Activate or deactivate a customer",
)
def update_customer_status_route(
    customer_id: UUID,
    data: schemas.CustomerStatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("customer:update")),
):
    """Update a customer's status (active, inactive, suspended)."""
    service = CustomerService(db)
    return service.update_customer_status(
        customer_id=customer_id, tenant_id=current_user.tenant_id, data=data
    )


@router.post(
    "/{customer_id}/kyc",
    response_model=schemas.KYCResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new KYC document to a customer",
)
def add_kyc_document_route(
    customer_id: UUID,
    doc_type: KYCDocumentTypeEnum = Form(...),
    doc_number: str = Form(...),
    doc_front: UploadFile = File(..., description="Front image of the document"),
    doc_back: Optional[UploadFile] = File(
        None, description="Back image (if applicable)"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("customer:update")),
):
    """
    Upload a new KYC document (e.g., Passport, Driver's License) for a customer.
    New documents are always set to 'pending' verification.
    """
    service = CustomerService(db)
    return service.add_kyc_document(
        customer_id=customer_id,
        tenant_id=current_user.tenant_id,
        doc_type=doc_type,
        doc_number=doc_number,
        doc_front=doc_front,
        doc_back=doc_back,
    )


@router.patch(
    "/kyc/{kyc_id}/status",
    response_model=schemas.KYCResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify or reject a pending KYC document",
)
def update_kyc_status_route(
    kyc_id: UUID,
    data: schemas.KYCStatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("kyc:verify")),
):
    """
    (Manager/Admin Only) Update the status of a pending KYC document
    to 'verified' or 'rejected'.
    """
    service = CustomerService(db)
    return service.update_kyc_status(
        kyc_id=kyc_id, tenant_id=current_user.tenant_id, status=data.verified
    )

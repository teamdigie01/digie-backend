from fastapi import APIRouter, Depends, status, HTTPException, Query
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional

from app.db.session import get_db
from app.models.user_model import User
from app.services.inventory_service import InventoryService
from app.utils.auth_util import require_permissions

# Make sure to create this file
from app.schemas import inventory_schema as schemas
from app.exceptions import UserValidationError

router = APIRouter(prefix="/inventory", tags=["Inventory Management"])

# ==========================================
#         STOCK VIEW ROUTES
# ==========================================


@router.get(
    "/main",
    response_model=List[schemas.MainInventoryResponse],
    status_code=status.HTTP_200_OK,
    summary="Get Main Warehouse Stock",
)
def get_main_inventory_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory:read")),
):
    """Get all stock levels in the Main Warehouse."""
    service = InventoryService(db)
    return service.get_main_inventory(tenant_id=current_user.tenant_id)


@router.get(
    "/hubs",
    status_code=status.HTTP_200_OK,
    summary="Get All Hub Stock (Confirmed & In-Transit)",
)
def get_all_hub_stock_route(
    hub_id: Optional[UUID] = Query(None, description="Filter by a specific hub ID"),
    product_id: Optional[UUID] = Query(None, description="Filter by a specific product ID"),
    
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory:read")),
):
    """
    Get all stock levels related to hubs, including both
    CONFIRMED stock (at the hub) and IN-TRANSIT stock (on the way).
    """
    service = InventoryService(db)
    return service.get_all_hub_stock(
        tenant_id=current_user.tenant_id,
        hub_id=hub_id,
        product_id=product_id
    )

@router.get(
    "/agents",
    status_code=status.HTTP_200_OK,
    summary="Get Agent Stock",
)
def get_all_agent_stock_route(
    agent_id: Optional[UUID] = Query(None, description="Filter by a specific agent ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory:read")),
):
    """
    Get all stock levels held by Agents.
    Can be filtered by a specific agent_id.
    """
    service = InventoryService(db)
    return service.get_all_agent_stock(
        tenant_id=current_user.tenant_id, agent_id=agent_id
    )


@router.get("/movements", status_code=status.HTTP_200_OK, summary="Get Movement Ledger")
def get_movement_ledger_route(
    product_id: Optional[UUID] = None,
    hub_id: Optional[UUID] = None,
    agent_id: Optional[UUID] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory:read")),
):
    """Get the full inventory movement ledger, with optional filters."""
    service = InventoryService(db)
    return service.get_movement_ledger(
        tenant_id=current_user.tenant_id,
        product_id=product_id,
        hub_id=hub_id,
        agent_id=agent_id,
    )


# ==========================================
#         STOCK ACTION ROUTES
# ==========================================


@router.post(
    "/receive",
    response_model=schemas.InventoryMovementResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Receive New Stock (Main Warehouse)",
)
def receive_stock_route(
    data: schemas.StockReceiveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory:move")),
):
    """Receive new stock from a supplier into the Main Warehouse."""
    service = InventoryService(db)
    try:
        return service.receive_stock_in_main(
            data=data, tenant_id=current_user.tenant_id, user_id=current_user.id
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/transfer/main-to-hub",
    response_model=schemas.InventoryMovementResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Initiate Main-to-Hub Transfer",
)
def transfer_main_to_hub_route(
    data: schemas.TransferMainToHubRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory:move")),
):
    """
    Initiate a transfer from the Main Warehouse to a Hub.
    This moves stock to 'in-transit'.
    """
    service = InventoryService(db)
    try:
        return service.initiate_main_to_hub_transfer(
            data=data, tenant_id=current_user.tenant_id, user_id=current_user.id
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/transfer/hub-to-hub",
    response_model=schemas.InventoryMovementResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Initiate Hub-to-Hub Transfer",
)
def transfer_hub_to_hub_route(
    data: schemas.TransferHubToHubRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory:move")),
):
    """
    Initiate a transfer from one Hub to another.
    This moves stock to 'in-transit'.
    """
    service = InventoryService(db)
    try:
        return service.initiate_hub_to_hub_transfer(
            data=data, tenant_id=current_user.tenant_id, user_id=current_user.id
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.patch(
    "/transfer/{movement_id}/confirm",
    response_model=schemas.InventoryMovementResponse,
    status_code=status.HTTP_200_OK,
    summary="Confirm Transfer Receipt",
)
def confirm_transfer_receipt_route(
    movement_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory:move")),
):
    """
    Confirms receipt of an 'in-transit' transfer.
    This moves stock from 'in-transit' to the destination Hub.
    """
    service = InventoryService(db)
    try:
        return service.confirm_transfer_receipt(
            movement_id=movement_id,
            tenant_id=current_user.tenant_id,
            user_id=current_user.id,
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/assign/hub-to-agent",
    response_model=schemas.InventoryMovementResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Assign Stock to Agent",
)
def assign_to_agent_route(
    data: schemas.AssignAgentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory:move")),
):
    """Assign stock from an Agent's assigned Hub to the Agent."""
    service = InventoryService(db)
    try:
        return service.assign_to_agent(
            data=data, tenant_id=current_user.tenant_id, user_id=current_user.id
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/return/agent-to-hub",
    response_model=schemas.InventoryMovementResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Return Stock from Agent",
)
def return_from_agent_route(
    data: schemas.ReturnAgentToHubRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory:assign")),
):
    """Return stock from an Agent back to their assigned Hub."""
    service = InventoryService(db)
    try:
        return service.return_from_agent(
            data=data, tenant_id=current_user.tenant_id, user_id=current_user.id
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/log/sale",
    response_model=schemas.InventoryMovementResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Log an Agent Sale",
)
def log_agent_sale_route(
    data: schemas.LogSaleRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory:sale")),
):
    """Log a sale, removing stock from the specified agent."""
    service = InventoryService(db)
    try:
        return service.log_agent_sale(
            data=data, tenant_id=current_user.tenant_id, user_id=current_user.id
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/log/wastage",
    response_model=schemas.InventoryMovementResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Log Stock Wastage",
)
def log_wastage_route(
    data: schemas.LogWastageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory:adjust")),
):
    """Log lost or damaged stock from any location (main, hub, or agent)."""
    service = InventoryService(db)
    try:
        return service.log_stock_loss(
            data=data, tenant_id=current_user.tenant_id, user_id=current_user.id
        )
    except UserValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

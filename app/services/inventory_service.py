from sqlalchemy.orm import Session, joinedload, selectinload
from uuid import UUID
from typing import Optional, List
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime
from fastapi import HTTPException
from sqlalchemy import func

from app.models.inventory_model import Inventory
from app.models.product_model import Product
from app.models.hub_model import Hub
from app.models.hub_agent import HubAgent
from app.models.hub_product import HubProducts
from app.models.agent_stock_model import AgentStock
from app.models.user_model import User
from app.models.inventory_movement import (
    InventoryMovement,
    InventoryMovementTypeEnum,
    InventoryTransferStatusEnum,
)

from app.schemas import inventory_schema as schemas
from app.exceptions import UserValidationError


class InventoryService:
    def __init__(self, db: Session):
        self.db = db
    def _find_or_create_stock(
        self,
        tenant_id: UUID,
        product_id: UUID,
        hub_id: Optional[UUID] = None,
        agent_id: Optional[UUID] = None,
    ):
        """Finds or creates a stock-holding record and returns it."""

        # 1. Main Warehouse (Inventory)
        if hub_id is None and agent_id is None:
            stock = (
                self.db.query(Inventory)
                .filter_by(tenant_id=tenant_id, product_id=product_id)
                .first()
            )
            if not stock:
                stock = Inventory(
                    tenant_id=tenant_id, product_id=product_id, quantity=0
                )
                self.db.add(stock)
                self.db.flush()
            return stock

        # 2. Hub Stock (HubProducts)
        if hub_id and agent_id is None:
            stock = (
                self.db.query(HubProducts)
                .filter_by(tenant_id=tenant_id, product_id=product_id, hub_id=hub_id)
                .first()
            )
            if not stock:
                stock = HubProducts(
                    tenant_id=tenant_id,
                    product_id=product_id,
                    hub_id=hub_id,
                    quantity=0,
                )
                self.db.add(stock)
                self.db.flush()
            return stock

        # 3. Agent Stock (AgentStock)
        if agent_id:
            stock = (
                self.db.query(AgentStock)
                .filter_by(
                    tenant_id=tenant_id, product_id=product_id, agent_id=agent_id
                )
                .first()
            )
            if not stock:
                stock = AgentStock(
                    tenant_id=tenant_id,
                    product_id=product_id,
                    agent_id=agent_id,
                    quantity=0,
                )
                self.db.add(stock)
                self.db.flush()
            return stock

        raise UserValidationError("Invalid stock location specified.")

    # --- 1. RECEIVE STOCK ---

    def receive_stock_in_main(
        self, data: schemas.StockReceiveRequest, tenant_id: UUID, user_id: UUID
    ):
        """Adds new stock from a supplier to the main warehouse."""
        try:
            main_stock = self._find_or_create_stock(
                tenant_id=tenant_id, product_id=data.product_id
            )
            main_stock.quantity += data.quantity
            main_stock.last_restock_date = datetime.utcnow().date()

            movement = InventoryMovement(
                tenant_id=tenant_id,
                product_id=data.product_id,
                quantity=data.quantity,
                movement_type=InventoryMovementTypeEnum.INCOMING.value,
                initiated_by_user_id=user_id,
                confirmed_by_user_id=user_id,
                to_main_warehouse=True,
                transfer_status=InventoryTransferStatusEnum.COMPLETED.value,
                received_on=datetime.utcnow(),
                notes=data.notes,
            )
            self.db.add(movement)
            self.db.commit()
            self.db.refresh(movement)
            return movement
        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error receiving stock: {str(e)}")

    # --- 2. TRANSFER WORKFLOWS ---

    def initiate_main_to_hub_transfer(
        self, data: schemas.TransferMainToHubRequest, tenant_id: UUID, user_id: UUID
    ):
        """Moves stock from Main Warehouse to 'in-transit'."""

        # --- ADD THIS PRINT STATEMENT ---
        print("\n--- RUNNING LATEST initiate_main_to_hub_transfer CODE ---\n")

        try:
            main_stock = self._find_or_create_stock(
                tenant_id=tenant_id, product_id=data.product_id
            )
            if main_stock.quantity < data.quantity:
                raise UserValidationError(
                    f"Not enough stock in main warehouse. Have: {main_stock.quantity}"
                )

            main_stock.quantity -= data.quantity

            movement = InventoryMovement(
                tenant_id=tenant_id,
                product_id=data.product_id,
                quantity=data.quantity,
                movement_type=InventoryMovementTypeEnum.MAIN_TO_HUB.value,
                initiated_by_user_id=user_id,
                from_main_warehouse=True,
                to_hub_id=data.to_hub_id,
                transfer_status=InventoryTransferStatusEnum.IN_TRANSIT.value,
                transferred_on=datetime.utcnow(),
                notes=data.notes,
            )
            self.db.add(movement)
            self.db.commit()
            self.db.refresh(movement)
            return movement
        except Exception as e:
            self.db.rollback()
            # Provide the full error detail to the client
            raise HTTPException(500, f"Error initiating transfer: {str(e)}")

    def initiate_hub_to_hub_transfer(
        self, data: schemas.TransferHubToHubRequest, tenant_id: UUID, user_id: UUID
    ):
        """Moves stock from one Hub to 'in-transit'."""
        try:
            from_hub_stock = self._find_or_create_stock(
                tenant_id=tenant_id, product_id=data.product_id, hub_id=data.from_hub_id
            )
            if from_hub_stock.quantity < data.quantity:
                raise UserValidationError(
                    f"Not enough stock at hub. Have: {from_hub_stock.quantity}"
                )

            from_hub_stock.quantity -= data.quantity

            movement = InventoryMovement(
                tenant_id=tenant_id,
                product_id=data.product_id,
                quantity=data.quantity,
                movement_type=InventoryMovementTypeEnum.HUB_TO_HUB.value,
                initiated_by_user_id=user_id,
                from_hub_id=data.from_hub_id,
                to_hub_id=data.to_hub_id,
                transfer_status=InventoryTransferStatusEnum.IN_TRANSIT.value,
                transferred_on=datetime.utcnow(),
                notes=data.notes,
            )
            self.db.add(movement)
            self.db.commit()
            self.db.refresh(movement)
            return movement
        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error initiating transfer: {str(e)}")

    def confirm_transfer_receipt(
        self, movement_id: UUID, tenant_id: UUID, user_id: UUID
    ):
        """Confirms receipt of an 'in-transit' transfer, moving stock to the destination."""
        try:
            movement = (
                self.db.query(InventoryMovement)
                .filter_by(id=movement_id, tenant_id=tenant_id)
                .first()
            )

            if not movement:
                raise UserValidationError("Transfer not found.")
            if movement.transfer_status != InventoryTransferStatusEnum.IN_TRANSIT:
                raise UserValidationError(
                    f"Transfer is not 'in_transit'. Status: {movement.transfer_status.value}"
                )

            movement.transfer_status = InventoryTransferStatusEnum.COMPLETED.value
            movement.confirmed_by_user_id = user_id
            movement.received_on = datetime.utcnow()

            to_stock = self._find_or_create_stock(
                tenant_id=tenant_id,
                product_id=movement.product_id,
                hub_id=movement.to_hub_id,
            )
            to_stock.quantity += movement.quantity

            self.db.commit()
            self.db.refresh(movement)
            return movement
        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error confirming transfer: {str(e)}")

    # --- 3. AGENT WORKFLOWS ---

    def assign_to_agent(
        self, data: schemas.AssignAgentRequest, tenant_id: UUID, user_id: UUID
    ):
        """Moves stock from a Hub to an Agent. This is an instant transfer."""
        try:
            agent_hub_link = (
                self.db.query(HubAgent)
                .filter_by(tenant_id=tenant_id, agent_id=data.to_agent_id)
                .first()
            )
            if not agent_hub_link:
                raise UserValidationError("Agent is not assigned to any hub.")

            from_hub_id = agent_hub_link.hub_id

            from_hub_stock = self._find_or_create_stock(
                tenant_id=tenant_id, product_id=data.product_id, hub_id=from_hub_id
            )
            if from_hub_stock.quantity < data.quantity:
                raise UserValidationError(
                    f"Not enough stock at agent's hub. Have: {from_hub_stock.quantity}"
                )

            from_hub_stock.quantity -= data.quantity

            to_agent_stock = self._find_or_create_stock(
                tenant_id=tenant_id,
                product_id=data.product_id,
                agent_id=data.to_agent_id,
            )
            to_agent_stock.quantity += data.quantity

            movement = InventoryMovement(
                tenant_id=tenant_id,
                product_id=data.product_id,
                quantity=data.quantity,
                movement_type=InventoryMovementTypeEnum.HUB_TO_AGENT.value,
                initiated_by_user_id=user_id,
                confirmed_by_user_id=user_id,
                from_hub_id=from_hub_id,
                to_agent_id=data.to_agent_id,
                transfer_status=InventoryTransferStatusEnum.COMPLETED.value,
                transferred_on=datetime.utcnow(),
                received_on=datetime.utcnow(),
                notes=data.notes,
            )
            self.db.add(movement)
            self.db.commit()
            self.db.refresh(movement)
            return movement
        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error assigning stock to agent: {str(e)}")

    def return_from_agent(
        self, data: schemas.ReturnAgentToHubRequest, tenant_id: UUID, user_id: UUID
    ):
        """Moves stock from an Agent back to their assigned Hub."""
        try:
            from_agent_stock = self._find_or_create_stock(
                tenant_id=tenant_id,
                product_id=data.product_id,
                agent_id=data.from_agent_id,
            )
            if from_agent_stock.quantity < data.quantity:
                raise UserValidationError(
                    f"Not enough stock with agent. Have: {from_agent_stock.quantity}"
                )

            agent_hub_link = (
                self.db.query(HubAgent)
                .filter_by(tenant_id=tenant_id, agent_id=data.from_agent_id)
                .first()
            )
            if not agent_hub_link:
                raise UserValidationError("Agent is not assigned to any hub.")

            to_hub_id = agent_hub_link.hub_id

            from_agent_stock.quantity -= data.quantity

            to_hub_stock = self._find_or_create_stock(
                tenant_id=tenant_id, product_id=data.product_id, hub_id=to_hub_id
            )
            to_hub_stock.quantity += data.quantity

            movement = InventoryMovement(
                tenant_id=tenant_id,
                product_id=data.product_id,
                quantity=data.quantity,
                movement_type=InventoryMovementTypeEnum.AGENT_RETURN.value,
                initiated_by_user_id=user_id,
                confirmed_by_user_id=user_id,
                from_agent_id=data.from_agent_id,
                to_hub_id=to_hub_id,
                transfer_status=InventoryTransferStatusEnum.COMPLETED.value,
                transferred_on=datetime.utcnow(),
                received_on=datetime.utcnow(),
                notes=data.notes,
            )
            self.db.add(movement)
            self.db.commit()
            self.db.refresh(movement)
            return movement
        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error returning stock from agent: {str(e)}")

    # --- 4. STOCK LOGGING (SALE, WASTAGE) ---

    def log_agent_sale(
        self, data: schemas.LogSaleRequest, tenant_id: UUID, user_id: UUID
    ):
        """Logs a sale, decrementing stock from an agent."""
        try:
            agent_stock = self._find_or_create_stock(
                tenant_id=tenant_id, product_id=data.product_id, agent_id=data.agent_id
            )
            if agent_stock.quantity < data.quantity:
                raise UserValidationError(
                    f"Not enough stock with agent. Have: {agent_stock.quantity}"
                )

            agent_stock.quantity -= data.quantity

            movement = InventoryMovement(
                tenant_id=tenant_id,
                product_id=data.product_id,
                quantity=data.quantity,
                movement_type=InventoryMovementTypeEnum.AGENT_SALE.value,
                initiated_by_user_id=user_id,
                confirmed_by_user_id=user_id,
                from_agent_id=data.agent_id,
                transfer_status=InventoryTransferStatusEnum.COMPLETED.value,
                received_on=datetime.utcnow(),
                notes=data.notes,
            )
            self.db.add(movement)
            self.db.commit()
            self.db.refresh(movement)
            return movement
        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error logging sale: {str(e)}")

    def log_stock_loss(
        self, data: schemas.LogWastageRequest, tenant_id: UUID, user_id: UUID
    ):
        """Logs wastage, decrementing stock from any location."""
        try:
            from_main = data.location_type == "main"
            from_hub = data.location_type == "hub"
            from_agent = data.location_type == "agent"

            stock = self._find_or_create_stock(
                tenant_id=tenant_id,
                product_id=data.product_id,
                hub_id=data.location_id if from_hub else None,
                agent_id=data.location_id if from_agent else None,
            )
            if stock.quantity < data.quantity:
                raise UserValidationError(
                    f"Not enough stock at location. Have: {stock.quantity}"
                )

            stock.quantity -= data.quantity

            movement = InventoryMovement(
                tenant_id=tenant_id,
                product_id=data.product_id,
                quantity=data.quantity,
                movement_type=InventoryMovementTypeEnum.WASTAGE.value,
                initiated_by_user_id=user_id,
                confirmed_by_user_id=user_id,
                from_main_warehouse=from_main,
                from_hub_id=data.location_id if from_hub else None,
                from_agent_id=data.location_id if from_agent else None,
                transfer_status=InventoryTransferStatusEnum.COMPLETED.value,
                received_on=datetime.utcnow(),
                notes=data.notes,
            )
            self.db.add(movement)
            self.db.commit()
            self.db.refresh(movement)
            return movement
        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Error logging stock loss: {str(e)}")

    # --- 5. READ METHODS ---

    def get_main_inventory(self, tenant_id: UUID):
        """Gets all stock in the main warehouse."""
        items = (
            self.db.query(Inventory, Product.name, Product.unit_number)
            .join(Product, Product.id == Inventory.product_id)
            .filter(Inventory.tenant_id == tenant_id)
            .all()
        )
        return [
            {
                "product_id": item.product_id,
                "product_name": name,
                "quantity": item.quantity,
                "product_unit_number": unit_number,
                "last_restock_date": item.last_restock_date,
            }
            for item, name, unit_number in items
        ]

    def get_all_hub_stock(
        self,
        tenant_id: UUID,
        hub_id: Optional[UUID] = None,
        product_id: Optional[UUID] = None,
    ):
        """
        Gets a flat list of all stock items related to hubs,
        including both CONFIRMED and IN-TRANSIT items.
        """

        response_list = []

        # --- 1. Get CONFIRMED Stock (from HubProducts) ---
        confirmed_query = (
            self.db.query(
                HubProducts,
                Product.name,
                Product.unit_number,
                Product.price,
                Product.warranty_period_days,
                Hub.hub_name,
                Inventory.last_restock_date,
            )
            .join(Product, Product.id == HubProducts.product_id)
            .join(Hub, Hub.id == HubProducts.hub_id)
            .outerjoin(Inventory, Inventory.product_id == HubProducts.product_id)
            .filter(HubProducts.tenant_id == tenant_id)
        )

        if hub_id:
            confirmed_query = confirmed_query.filter(HubProducts.hub_id == hub_id)
        if product_id:
            confirmed_query = confirmed_query.filter(
                HubProducts.product_id == product_id
            )

        confirmed_items = confirmed_query.all()

        for (
            item,
            prod_name,
            unit_num,
            price,
            warranty,
            hub_name,
            restock_date,
        ) in confirmed_items:
            response_list.append(
                {
                    "status": "confirmed",
                    "movement_id": None, 
                    "hub_id": item.hub_id,
                    "hub_name": hub_name,
                    "product_id": item.product_id,
                    "product_name": prod_name,
                    "quantity": item.quantity,
                    "product_unit_number": unit_num,
                    "product_price": price,
                    "product_warranty_days": warranty,
                    "last_restock_date": restock_date,
                }
            )

        # --- 2. Get IN-TRANSIT Stock (from InventoryMovement) ---
        in_transit_query = (
            self.db.query(InventoryMovement)
            .options(
                joinedload(InventoryMovement.product),
                joinedload(InventoryMovement.to_hub),
            )
            .filter(
                InventoryMovement.tenant_id == tenant_id,
                InventoryMovement.transfer_status
                == InventoryTransferStatusEnum.IN_TRANSIT.value,
                InventoryMovement.to_hub_id != None,
            )
        )

        if hub_id:
            in_transit_query = in_transit_query.filter(
                InventoryMovement.to_hub_id == hub_id
            )
        if product_id:
            in_transit_query = in_transit_query.filter(
                InventoryMovement.product_id == product_id
            )

        in_transit_items = in_transit_query.all()

        for m in in_transit_items:
            if not m.product or not m.to_hub:
                continue

            response_list.append(
                {
                    "status": "in_transit",
                    "movement_id": m.id,
                    "hub_id": m.to_hub_id,
                    "hub_name": m.to_hub.hub_name,
                    "product_id": m.product_id,
                    "product_name": m.product.name,
                    "quantity": m.quantity,
                    "product_unit_number": m.product.unit_number,
                    "product_price": m.product.price,
                    "product_warranty_days": m.product.warranty_period_days,
                    "last_restock_date": None,
                }
            )

        return response_list

    def get_all_agent_stock(
        self, tenant_id: UUID, agent_id: Optional[UUID] = None
    ):
        """
        Gets all stock held by agents, including full product details.
        If agent_id is provided, filters for only that agent.
        """
        
        # --- UPDATED QUERY to fetch full objects ---
        query = (
            self.db.query(
                AgentStock,
                Product,                  # <-- Get the whole Product object
                Inventory.last_restock_date,
                User,                     # <-- Get the whole User object
                Hub                       # <-- Get the whole Hub object
            )
            .join(Product, Product.id == AgentStock.product_id)
            .join(User, User.id == AgentStock.agent_id)
            .join(Inventory, Inventory.product_id == AgentStock.product_id)
            .outerjoin(HubAgent, HubAgent.agent_id == User.id)
            .outerjoin(Hub, Hub.id == HubAgent.hub_id)
            .filter(AgentStock.tenant_id == tenant_id)
            .options(
                # --- NEW: Eagerly load the payment_methods for each product ---
                selectinload(Product.payment_methods)
            )
        )

        if agent_id:
            query = query.filter(AgentStock.agent_id == agent_id)

        items = query.all()

        # --- UPDATED RESPONSE to map from the objects ---
        response = []
        # The loop now unpacks the full objects
        for item, product, restock_date, agent, hub in items:
            response.append({
                "agent_id": item.agent_id,
                "agent_name": f"{agent.first_name} {agent.last_name}",
                "hub_id": hub.id if hub else None,
                "hub_name": hub.hub_name if hub else None,
                "product_id": item.product_id,
                "product_name": product.name,
                "quantity": item.quantity,
                
                # All product details are now available
                "product_unit_number": product.unit_number,
                "last_restock_date": restock_date,
                "product_price": product.price,
                "product_warranty_days": product.warranty_period_days,
                
                # --- NEW: Map the loaded payment methods ---
                "product_payment_methods": [pm.payment_method for pm in product.payment_methods]
            })
            
        return response

    def get_movement_ledger(
        self,
        tenant_id: UUID,
        product_id: Optional[UUID] = None,
        hub_id: Optional[UUID] = None,
        agent_id: Optional[UUID] = None,
    ):
        """Gets the full movement ledger, with optional filters."""
        query = (
            self.db.query(InventoryMovement)
            .filter(InventoryMovement.tenant_id == tenant_id)
            .options(
                # Eagerly load all related models to get their names
                selectinload(InventoryMovement.product),
                selectinload(InventoryMovement.initiated_by),
                selectinload(InventoryMovement.confirmed_by),
                selectinload(InventoryMovement.from_hub),
                selectinload(InventoryMovement.to_hub),
                selectinload(InventoryMovement.from_agent),
                selectinload(InventoryMovement.to_agent),
            )
        )

        if product_id:
            query = query.filter(InventoryMovement.product_id == product_id)
        if hub_id:
            query = query.filter(
                (InventoryMovement.from_hub_id == hub_id)
                | (InventoryMovement.to_hub_id == hub_id)
            )
        if agent_id:
            query = query.filter(
                (InventoryMovement.from_agent_id == agent_id)
                | (InventoryMovement.to_agent_id == agent_id)
            )

        movements = query.order_by(InventoryMovement.created_at.desc()).all()

        # --- Manually build the user-friendly response ---
        response = []
        for m in movements:
            response.append(
                {
                    "id": m.id,
                    "created_at": m.created_at,
                    "product_id": m.product_id,
                    "product_name": m.product.name if m.product else None,
                    "quantity": m.quantity,
                    "movement_type": m.movement_type,
                    "transfer_status": m.transfer_status,
                    "notes": m.notes,
                    "initiated_by_user_id": m.initiated_by_user_id,
                    "initiated_by_name": (
                        f"{m.initiated_by.first_name} {m.initiated_by.last_name}"
                        if m.initiated_by
                        else None
                    ),
                    "confirmed_by_user_id": m.confirmed_by_user_id,
                    "confirmed_by_name": (
                        f"{m.confirmed_by.first_name} {m.confirmed_by.last_name}"
                        if m.confirmed_by
                        else None
                    ),
                    "from_main_warehouse": m.from_main_warehouse,
                    "from_hub_id": m.from_hub_id,
                    "from_hub_name": m.from_hub.hub_name if m.from_hub else None,
                    "from_agent_id": m.from_agent_id,
                    "from_agent_name": (
                        f"{m.from_agent.first_name} {m.from_agent.last_name}"
                        if m.from_agent
                        else None
                    ),
                    "to_main_warehouse": m.to_main_warehouse,
                    "to_hub_id": m.to_hub_id,
                    "to_hub_name": m.to_hub.hub_name if m.to_hub else None,
                    "to_agent_id": m.to_agent_id,
                    "to_agent_name": (
                        f"{m.to_agent.first_name} {m.to_agent.last_name}"
                        if m.to_agent
                        else None
                    ),
                    "transferred_on": m.transferred_on,
                    "received_on": m.received_on,
                }
            )

        return response

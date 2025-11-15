from sqlalchemy.orm import Session, selectinload, aliased
from uuid import UUID
from typing import Optional
from fastapi import HTTPException, status

from app.models.tenant_model import Tenant
from app.models.user_model import User
from app.schemas.tenant_schema import TenantCreate, TenantUpdate, TenantResponse
from app.exceptions import UserValidationError
from app.models.hub_agent import HubAgent
from app.models.role_model import Role
from app.models.hub_model import Hub


class TenantService:
    """Tenant management service."""

    def __init__(self, db: Session):
        self.db = db

    # ---------- HELPER: Build response with counts ----------
    def build_tenant_response(self, tenant: Tenant) -> TenantResponse:
        return TenantResponse(
            id=tenant.id,
            name=tenant.name,
            sub_domain=tenant.sub_domain,
            description=tenant.description,
            is_active=tenant.is_active,
            email=tenant.email,
            admin_id=tenant.admin_id,
            created_at=tenant.created_at,
            updated_at=tenant.updated_at,
            admin=tenant.admin,
            users_count=len(tenant.users),
            customers_count=len(tenant.customers),
            hubs_count=len(tenant.hubs),
            products_count=len(tenant.products),
            locations_count=len(tenant.locations),
        )

    # ---------- GET ALL TENANTS ----------
    def get_all_tenants(self) -> list[TenantResponse]:
        tenants = (
            self.db.query(Tenant)
            .options(
                selectinload(Tenant.admin),
                selectinload(Tenant.users),
                selectinload(Tenant.customers),
                selectinload(Tenant.hubs),
                selectinload(Tenant.products),
                selectinload(Tenant.locations),
            )
            .all()
        )

        return [self.build_tenant_response(t) for t in tenants]

    # ---------- GET TENANT BY ID ----------
    def get_tenant_by_id(self, tenant_id: UUID) -> TenantResponse:
        tenant = (
            self.db.query(Tenant)
            .options(
                selectinload(Tenant.admin),
                selectinload(Tenant.users),
                selectinload(Tenant.customers),
                selectinload(Tenant.hubs),
                selectinload(Tenant.products),
                selectinload(Tenant.locations),
            )
            .filter(Tenant.id == tenant_id)
            .first()
        )

        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")
        return self.build_tenant_response(tenant)

    # ---------- GET TENANT AGENT ----------
    def get_tenant_agents(
        self, tenant_id: UUID, assigned_to_hub: Optional[bool] = None
    ) -> list[User]:
        """Get agents for a tenant, optionally filtering by hub assignment."""
        query = self.db.query(User).filter(
            User.tenant_id == tenant_id, User.is_agent == True
        )

        if assigned_to_hub is True:
            # Agents assigned to a hub
            query = query.join(HubAgent, HubAgent.agent_id == User.id)
        elif assigned_to_hub is False:
            # Agents not assigned to any hub
            subquery = self.db.query(HubAgent.agent_id).subquery()
            query = query.filter(~User.id.in_(subquery))

        return query.all()

    # ---------- GET ALL TENANT STAFF (UPDATED) ----------
    def get_tenant_staff(self, tenant_id: UUID):
        """Get detailed staff info for a specific tenant including added_by, role, and hub for agents"""

        AddedBy = aliased(User)
        RoleAlias = aliased(Role)

        staff_members = (
            self.db.query(
                User, 
                AddedBy, 
                RoleAlias, 
                Hub # <-- 1. Select the Hub model
            )
            .outerjoin(AddedBy, User.added_by_id == AddedBy.id)
            .outerjoin(RoleAlias, User.role_id == RoleAlias.id)
            # --- 2. Add outer joins to get the hub ---
            .outerjoin(HubAgent, User.id == HubAgent.agent_id)
            .outerjoin(Hub, HubAgent.hub_id == Hub.id)
            .filter(User.tenant_id == tenant_id)
            .all()
        )

        result = []
        # --- 3. Unpack the 'hub' from the query result ---
        for staff, added_by, role, hub in staff_members:
            result.append(
                {
                    "id": staff.id,
                    "first_name": staff.first_name,
                    "last_name": staff.last_name,
                    "sex": staff.sex.value if staff.sex else None,
                    "status": staff.status.value if staff.status else None,
                    "email": staff.email,
                    "phone": staff.phone,
                    "is_agent": staff.is_agent,
                    "agent_code": staff.agent_code,
                    
                    # --- 4. Populate the hub data ---
                    # This will be populated if the user is an agent assigned to a hub, otherwise it will be null.
                    "hub": {
                        "id": hub.id if hub else None,
                        "name": hub.hub_name if hub else None,
                    },
                    
                    "role": {
                        "id": role.id if role else None,
                        "name": role.name if role else None,
                    },
                    "added_by": {
                        "id": added_by.id if added_by else None,
                        "first_name": added_by.first_name if added_by else None,
                        "last_name": added_by.last_name if added_by else None,
                        "email": added_by.email if added_by else None,
                    },
                    "last_login": staff.last_login,
                    "failed_login_attempts": staff.failed_login_attempts,
                    "must_change_password": staff.must_change_password,
                    "created_at": staff.created_at,
                    "updated_at": staff.updated_at,
                }
            )

        return result

    # ---------- CREATE TENANT ----------
    def create_tenant(self, tenant_data: TenantCreate):
        if self.db.query(Tenant).filter(Tenant.name == tenant_data.name).first():
            raise UserValidationError(message="Tenant with that name already exists")
        tenant = Tenant(**tenant_data.model_dump())
        self.db.add(tenant)
        self.db.commit()
        self.db.refresh(tenant)
        return {
            "detail": f"Tenant '{tenant.name}' created successfully",
            "status": "success",
        }

    # ---------- UPDATE TENANT ----------
    def update_tenant(self, tenant_id: UUID, updates: TenantUpdate):
        tenant = self.get_tenant_by_id(tenant_id)
        for key, value in updates.model_dump(exclude_unset=True).items():
            setattr(tenant, key, value)
        self.db.commit()
        self.db.refresh(tenant)
        return {
            "detail": f"Tenant '{tenant.name}' updated successfully",
            "status": "success",
        }

    # ---------- DELETE TENANT ----------
    def delete_tenant(self, tenant_id: UUID):
        tenant = self.get_tenant_by_id(tenant_id)
        self.db.delete(tenant)
        self.db.commit()
        return {
            "detail": f"Tenant '{tenant.name}' deleted successfully",
            "status": "success",
        }

from sqlalchemy.orm import Session, selectinload
from uuid import UUID
from fastapi import HTTPException, status
from app.models.role_model import Role
from app.models.permission_model import Permission
from app.schemas.role_schema import RoleCreate, RoleUpdate
from app.exceptions import UserValidationError


class RoleService:
    """Role management service."""

    def __init__(self, db: Session):
        self.db = db

    def get_all_roles(self):
        return self.db.query(Role).options(selectinload(Role.permissions)).all()

    def get_tenant_level_roles(self):
        roles = (
            self.db.query(Role).filter(Role.name.in_(["agent", "tenant_admin"])).all()
        )
        return [{"name": role.name, "id": role.id} for role in roles]

    def get_role_by_id(self, role_id: UUID):
        role = (
            self.db.query(Role)
            .options(selectinload(Role.permissions))
            .filter(Role.id == role_id)
            .first()
        )
        if not role:
            raise HTTPException(status_code=404, detail="Role not found")
        return role

    def create_role(self, role_data: RoleCreate):
        if self.db.query(Role).filter(Role.name == role_data.name).first():
            raise UserValidationError(message="Role with that name already exists")

        role = Role(name=role_data.name)

        if role_data.permission_ids:
            permissions = (
                self.db.query(Permission)
                .filter(Permission.id.in_(role_data.permission_ids))
                .all()
            )
            if len(permissions) != len(role_data.permission_ids):
                raise UserValidationError("One or more permission_ids are invalid")
            role.permissions = permissions

        self.db.add(role)
        self.db.commit()
        self.db.refresh(role)

        return {
            "detail": f"Role '{role.name}' created successfully",
            "status": "success",
        }

    def update_role(self, role_id: UUID, updates: RoleUpdate):
        role = self.db.query(Role).filter(Role.id == role_id).first()
        if not role:
            raise HTTPException(status_code=404, detail="Role not found")

        if updates.name:
            role.name = updates.name

        if updates.permission_ids is not None:
            permissions = (
                self.db.query(Permission)
                .filter(Permission.id.in_(updates.permission_ids))
                .all()
            )
            if len(permissions) != len(updates.permission_ids):
                raise UserValidationError("One or more permission_ids are invalid")
            role.permissions = permissions

        self.db.commit()
        self.db.refresh(role)

        return {
            "detail": f"Role '{role.name}' updated successfully",
            "status": "success",
        }

    def delete_role(self, role_id: UUID):
        role = self.db.query(Role).filter(Role.id == role_id).first()
        if not role:
            raise HTTPException(status_code=404, detail="Role not found")

        self.db.delete(role)
        self.db.commit()

        return {
            "detail": f"Role '{role.name}' deleted successfully",
            "status": "success",
        }

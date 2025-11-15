from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.models.permission_model import Permission
from app.models.role_model import Role
from app.schemas.permission_schema import PermissionCreate, PermissionUpdate


class PermissionService:
    """Service layer for managing permissions."""

    def __init__(self, db: Session):
        self.db = db

    def get_all_permissions(self):
        """Retrieve all permissions."""
        return self.db.query(Permission).order_by(Permission.name).all()

    def get_permission_by_id(self, permission_id: UUID):
        """Retrieve a single permission by ID."""
        permission = (
            self.db.query(Permission).filter(Permission.id == permission_id).first()
        )
        if not permission:
            raise HTTPException(status_code=404, detail="Permission not found")
        return permission

    def create_permission(self, data: PermissionCreate):
        """Create a new permission and optionally associate it with roles."""
        # Check for duplicates
        if self.db.query(Permission).filter(Permission.code == data.code).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Permission code '{data.code}' already exists.",
            )

        # Create permission
        permission = Permission(**data.dict(exclude={"role_ids"}))
        self.db.add(permission)
        self.db.commit()
        self.db.refresh(permission)

        # Assign to roles if provided
        if data.role_ids:
            roles = self.db.query(Role).filter(Role.id.in_(data.role_ids)).all()
            if len(roles) != len(data.role_ids):
                raise HTTPException(
                    status_code=400, detail="One or more role_ids are invalid."
                )
            for role in roles:
                role.permissions.append(permission)
            self.db.commit()

        return {
            "detail": f"Permission '{permission.name}' created successfully.",
            "status": "success",
        }

    def create_permission_and_assign_all_roles(self, data: PermissionCreate):
        """
        Create a new permission and associate it with all existing roles.
        """
        # Check for duplicates
        if self.db.query(Permission).filter(Permission.code == data.code).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Permission code '{data.code}' already exists.",
            )

        # Create permission
        permission = Permission(**data.dict(exclude={"role_ids"}))
        self.db.add(permission)
        self.db.commit()
        self.db.refresh(permission)

        # Assign to all roles
        all_roles = self.db.query(Role).all()
        for role in all_roles:
            role.permissions.append(permission)

        self.db.commit()

        return {
            "detail": f"Permission '{permission.name}' created and assigned to all roles successfully.",
            "status": "success",
        }

    def update_permission(self, permission_id: UUID, data: PermissionUpdate):
        """Update an existing permission and optionally its assigned roles."""
        permission = self.get_permission_by_id(permission_id)

        # Update basic fields
        if data.name:
            permission.name = data.name
        if data.code:
            existing = (
                self.db.query(Permission)
                .filter(Permission.code == data.code, Permission.id != permission_id)
                .first()
            )
            if existing:
                raise HTTPException(
                    status_code=400,
                    detail=f"Permission code '{data.code}' already exists.",
                )
            permission.code = data.code
        if data.description is not None:
            permission.description = data.description

        if data.role_ids is not None:
            # Fetch roles
            roles = self.db.query(Role).filter(Role.id.in_(data.role_ids)).all()
            print(roles)
            if len(roles) != len(data.role_ids):
                raise HTTPException(
                    status_code=400, detail="One or more role_ids are invalid."
                )

            # Clear current roles
            permission.roles.clear()

            # Assign new roles
            for role in roles:
                role.permissions.append(permission)

        self.db.commit()
        self.db.refresh(permission)

        return {
            "detail": f"Permission '{permission.name}' updated successfully.",
            "status": "success",
        }


    def delete_permission(self, permission_id: UUID):
        """Delete a permission."""
        permission = self.get_permission_by_id(permission_id)
        self.db.delete(permission)
        self.db.commit()
        return {
            "detail": f"Permission '{permission.name}' deleted successfully.",
            "status": "success",
        }

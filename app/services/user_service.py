from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from fastapi import HTTPException
from app.models.user_model import User, StatusEnum
from app.schemas.user_schema import UserResponse, UserCreate, UserUpdate
from app.utils.security_util import generate_random_password, hash_password
from app.exceptions import UserValidationError
from app.services.email_service import EmailService
from app.models.hub_agent import HubAgent
from app.models.hub_model import Hub


class UserService:

    def __init__(self, db: Session, current_user: User):
        self.db = db
        self.current_user = current_user  # used for authorization checks

    # --- ADD User with auto-generated password ---
    def create_user(self, user_data: UserCreate) -> UserResponse:
        password = generate_random_password()
        hashed_password = hash_password(password)

        # Check for duplicates
        if self.db.query(User).filter(User.email == user_data.email).first():
            raise UserValidationError("User with that email already exists")
        if (
            user_data.phone
            and self.db.query(User).filter(User.phone == user_data.phone).first()
        ):
            raise UserValidationError("User with that phone number already exists")

        user = User(
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            email=user_data.email,
            phone=user_data.phone,
            sex=user_data.sex,
            password=hashed_password,
            tenant_id=user_data.tenant_id,
            role_id=user_data.role_id,
            added_by_id=self.current_user.id,
            is_agent=user_data.is_agent,
            agent_code=user_data.agent_code,
            must_change_password=True,
        )

        try:
            # Add user but do not commit yet
            self.db.add(user)
            self.db.flush()

            # If user is an agent, optionally assign hub and manager role
            if user_data.is_agent and user_data.hub_id:
                hub = self.db.query(Hub).filter(Hub.id == user_data.hub_id).first()
                if not hub:
                    raise HTTPException(status_code=404, detail="Hub not found")

                # Prevent multiple managers per hub unless replacing intentionally
                if user_data.is_manager:
                    if hub.manager_id and hub.manager_id != user.id:
                        raise HTTPException(
                            status_code=400,
                            detail="This hub already has a manager assigned",
                        )
                    hub.manager_id = user.id

                # Create hub-agent relationship
                hub_agent = HubAgent(
                    tenant_id=user_data.tenant_id,
                    hub_id=user_data.hub_id,
                    agent_id=user.id,
                    is_manager=user_data.is_manager,
                )
                self.db.add(hub_agent)

            # Send password email
            email_service = EmailService()
            email_sent = email_service.send_password_email(
                to_email=user.email, password=password
            )
            if not email_sent:
                raise HTTPException(status_code=500, detail="Failed to send email")

            # Commit everything
            self.db.commit()
            self.db.refresh(user)
            return self._map_to_response(user)

        except Exception as e:
            self.db.rollback()
            raise HTTPException(
                status_code=500, detail=f"Failed to create user: {str(e)}"
            )


    # --- READ ---
    def get_all_users(self, offset: int = 0, limit: int = 100) -> List[UserResponse]:
        users = (
            self.db.query(User)
            .options(joinedload(User.tenant), joinedload(User.role))
            .limit(limit)
            .offset(offset)
            .all()
        )
        return [self._map_to_response(u) for u in users]

    def get_all_users(self, offset: int = 0, limit: int = 100) -> List[UserResponse]:
        users = (
            self.db.query(User)
            .options(joinedload(User.tenant), joinedload(User.role))
            .limit(limit)
            .offset(offset)
            .all()
        )
        return [self._map_to_response(u) for u in users]

    def get_user_by_id(self, user_id: str) -> Optional[UserResponse]:
        user = (
            self.db.query(User)
            .options(joinedload(User.tenant), joinedload(User.role))
            .filter(User.id == user_id)
            .first()
        )
        if not user:
            return None
        return self._map_to_response(user)

    # --- UPDATE User with role-based restrictions ---
    def update_user(self, user_id: str, updates: UserUpdate) -> Optional[UserResponse]:
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            return None

        # Role-based authorization
        if updates.role_id:
            if self.current_user.role.name not in ["super_admin", "tenant_super_admin"]:
                raise PermissionError("You do not have permission to update roles")
            if self.current_user.role.name == "tenant_super_admin":
                if user.tenant_id != self.current_user.tenant_id:
                    raise PermissionError("You can only update users in your tenant")

        for field, value in updates.dict(exclude_unset=True).items():
            setattr(user, field, value)

        self.db.commit()
        self.db.refresh(user)
        return self._map_to_response(user)

    # --- SOFT DELETE ---
    def soft_delete_user(
        self, user_id: str, status: StatusEnum = StatusEnum.INACTIVE
    ) -> Optional[UserResponse]:
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            return None

        # Authorization: only super_admin or tenant_super_admin for other tenant
        if (
            self.current_user.role.name == "tenant_super_admin"
            and user.tenant_id != self.current_user.tenant_id
        ):
            raise PermissionError("You cannot delete users outside your tenant")

        user.status.value = status
        self.db.commit()
        self.db.refresh(user)
        return self._map_to_response(user)

    # --- CHANGE TENANT USER STATUS ---
    def change_user_status(
        self, user_id: str, status: StatusEnum
    ) -> Optional[UserResponse]:
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            return None

        if (
            self.current_user.role.name == "tenant_super_admin"
            and user.tenant_id != self.current_user.tenant_id
        ):
            raise PermissionError(
                "You cannot change status of users outside your tenant"
            )

        user.status = status

        self.db.commit()
        self.db.refresh(user)
        return self._map_to_response(user)

    # --- HELPER ---
    def _map_to_response(self, user: User) -> UserResponse:
        return UserResponse(
            id=user.id,
            first_name=user.first_name,
            last_name=user.last_name,
            email=user.email,
            phone=user.phone,
            sex=user.sex.value if user.sex else None,
            status=user.status.value if user.status else None,
            last_login=user.last_login,
            must_change_password=user.must_change_password,
            is_agent=user.is_agent,
            agent_code=user.agent_code,
            tenant_id=user.tenant_id,
            added_by_id=user.added_by_id,
            role_id=user.role_id,
            created_at=user.created_at,
            updated_at=user.updated_at,
            tenant=user.tenant.name if user.tenant else None,
            role=user.role.name if user.role else None,
        )

from sqlalchemy import Column, String, UUID, ForeignKey, Table
from .base_model import BaseModel
from sqlalchemy.orm import relationship

role_permissions_table = Table(
    "role_permissions",
    BaseModel.metadata,
    Column(
        "role_id",
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "permission_id",
        UUID(as_uuid=True),
        ForeignKey("permissions.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)



class Role(BaseModel):
    __tablename__ = "roles"

    name = Column(String(50), unique=True, nullable=False)

    users = relationship("User", back_populates="role")
    permissions = relationship(
        "Permission", secondary=role_permissions_table, back_populates="roles"
    )

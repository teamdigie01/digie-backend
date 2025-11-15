from sqlalchemy import Column, String, Text, ForeignKey, UUID
from sqlalchemy.orm import relationship
from .base_model import BaseModel
from .role_model import role_permissions_table


class Permission(BaseModel):
    __tablename__ = "permissions"

    name = Column(String(100), nullable=False, unique=True)
    code = Column(String(50), nullable=False, unique=True)
    description = Column(Text)

    roles = relationship(
        "Role", secondary=role_permissions_table, back_populates="permissions"
    )

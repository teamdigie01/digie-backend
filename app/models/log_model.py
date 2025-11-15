from sqlalchemy import Column, String, DateTime, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from .base_model import BaseModel
import datetime

class Log(BaseModel):
    __tablename__ = "logs"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    ip_address = Column(String(50), nullable=True)
    method = Column(String(10), nullable=True)
    endpoint = Column(String(255), nullable=True)
    status_code = Column(Integer, nullable=True)
    level = Column(String(50), nullable=False)
    message = Column(String(2000), nullable=False)

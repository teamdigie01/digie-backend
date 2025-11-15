from sqlalchemy import (
    Column,
    String,
    ForeignKey,
    Enum as SAEnum,  
    Float,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from enum import Enum as PyEnum
from .base_model import BaseModel


class ProductPaymentMethodEnum(PyEnum):
    PAYGO = "paygo"
    CASH = "cash"


class ProductPaymentMethod(BaseModel):
    __tablename__ = "product_payment_methods"

    product_id = Column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    
    payment_method = Column(
        SAEnum("paygo", "cash", name="product_paymentmethodenum"),
        nullable=False,
    )

    product = relationship("Product", back_populates="payment_methods")

    __table_args__ = (
        UniqueConstraint(
            "product_id", "payment_method", name="uq_product_payment_method"
        ),
    )


class Product(BaseModel):
    __tablename__ = "products"

    tenant_id = Column(ForeignKey("tenants.id"), nullable=False)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(String)
    price = Column(Float, nullable=False)
    category_id = Column(ForeignKey("product_categories.id"), nullable=False)
    unit_number = Column(String(255), nullable=False)
    warranty_period_days = Column(Integer)

    tenant = relationship("Tenant", back_populates="products")
    category = relationship("ProductCategory", back_populates="products")
    sales = relationship("Sale", back_populates="product")
    tokens = relationship(
        "Token", back_populates="product", cascade="all, delete-orphan"
    )

    payment_methods = relationship(
        "ProductPaymentMethod",
        back_populates="product",
        cascade="all, delete-orphan",
        lazy="joined",
    )

    inventories = relationship(
        "Inventory",
        back_populates="product",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
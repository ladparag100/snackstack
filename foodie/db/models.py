"""SQLAlchemy models for the Foodie menu catalog and orders."""

from __future__ import annotations

from sqlalchemy import Float, Integer, JSON, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class MenuItem(Base):
    __tablename__ = "menu_items"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[str] = mapped_column(String, nullable=False)
    cuisine: Mapped[str] = mapped_column(String, nullable=False)
    price: Mapped[int] = mapped_column(Integer, nullable=False)
    rating: Mapped[float] = mapped_column(Float, nullable=False)
    dietary_tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    description: Mapped[str] = mapped_column(String, nullable=False)
    availability: Mapped[str] = mapped_column(String, nullable=False, default="Available")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "cuisine": self.cuisine,
            "price": self.price,
            "rating": self.rating,
            "dietary_tags": list(self.dietary_tags),
            "description": self.description,
            "availability": self.availability,
        }


class Order(Base):
    __tablename__ = "orders"

    order_id: Mapped[str] = mapped_column(String, primary_key=True)
    item_id: Mapped[str] = mapped_column(String, nullable=False)
    item_name: Mapped[str] = mapped_column(String, nullable=False)
    customer_name: Mapped[str] = mapped_column(String, nullable=False)
    customer_email: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    price: Mapped[int] = mapped_column(Integer, nullable=False)
    order_date: Mapped[str] = mapped_column(String, nullable=False)
    estimated_delivery: Mapped[str] = mapped_column(String, nullable=False)
    tracking_id: Mapped[str] = mapped_column(String, nullable=False, unique=True)

    def to_dict(self) -> dict:
        return {
            "order_id": self.order_id,
            "item_id": self.item_id,
            "item_name": self.item_name,
            "customer_name": self.customer_name,
            "customer_email": self.customer_email,
            "status": self.status,
            "price": self.price,
            "order_date": self.order_date,
            "estimated_delivery": self.estimated_delivery,
            "tracking_id": self.tracking_id,
        }

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, String, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.enums import UserRole
from ..core.database import Base

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.service import Service


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )
    password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    full_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role", native_enum=True),
        nullable=False,
        default=UserRole.CUSTOMER,
        server_default=text("'CUSTOMER'"),
    )
    
    # Relationships
    created_services: Mapped[list[Service]] = relationship(
        "Service",
        back_populates="creator",
        foreign_keys="Service.created_by",
    )
    bookings: Mapped[list[Booking]] = relationship(
        "Booking",
        back_populates="customer",
        foreign_keys="Booking.customer_id",
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r} role={self.role.value}>"

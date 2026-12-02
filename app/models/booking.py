from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    Text,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.enums import BookingStatus
from ..core.database import Base


if TYPE_CHECKING:
    from app.models.service import Service
    from app.models.user import User


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint(
            "total_price >= 0", name="ck_bookings_total_price_non_negative"
        ),
        CheckConstraint(
            "notes IS NULL OR char_length(notes) <= 1000",
            name="ck_bookings_notes_max_length",
        ),
        Index("ix_bookings_customer_created", "customer_id", "created_at"),
        Index("ix_bookings_customer_scheduled", "customer_id", "scheduled_at"),
        Index("ix_bookings_status_scheduled", "status", "scheduled_at"),
        Index("ix_bookings_service_id", "service_id"),
        Index("ix_bookings_scheduled_at", "scheduled_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    service_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("services.id", ondelete="RESTRICT"),
        nullable=False,
    )
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, name="booking_status", native_enum=True),
        nullable=False,
        default=BookingStatus.PENDING,
        server_default=text("'PENDING'"),
    )
    total_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    customer: Mapped[User] = relationship(
        "User",
        back_populates="bookings",
        foreign_keys=[customer_id],
    )
    service: Mapped[Service] = relationship(
        "Service",
        back_populates="bookings",
        foreign_keys=[service_id],
    )

    def __repr__(self) -> str:
        return (
            f"<Booking id={self.id} customer_id={self.customer_id} "
            f"status={self.status.value}>"
        )

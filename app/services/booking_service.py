import math
import uuid
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.exceptions import (
    BookingAccessDeniedError,
    BookingNotFoundError,
    InvalidBookingTransitionError,
    ServiceNotFoundError,
    ServiceUnavailableError,
)
from app.models.booking import Booking
from app.models.enums import BookingStatus
from app.models.service import Service
from app.schemas.booking import (
    AdminBookingListParams,
    AdminBookingResponse,
    BookingCreate,
    BookingListParams,
    BookingResponse,
    BookingSortField,
    PaginatedAdminBookingResponse,
    PaginatedBookingResponse,
)
from app.schemas.service import SortDirection

ALLOWED_STATUS_TRANSITIONS: dict[BookingStatus, set[BookingStatus]] = {
    BookingStatus.PENDING: {BookingStatus.CONFIRMED, BookingStatus.CANCELLED},
    BookingStatus.CONFIRMED: {BookingStatus.IN_PROGRESS, BookingStatus.CANCELLED},
    BookingStatus.IN_PROGRESS: {BookingStatus.COMPLETED},
    BookingStatus.COMPLETED: set(),
    BookingStatus.CANCELLED: set(),
}

_SORT_COLUMN_MAP: dict[BookingSortField, Any] = {
    BookingSortField.SCHEDULED_AT: Booking.scheduled_at,
    BookingSortField.CREATED_AT: Booking.created_at,
    BookingSortField.TOTAL_PRICE: Booking.total_price,
}


def validate_status_transition(
    current_status: BookingStatus,
    new_status: BookingStatus,
) -> None:
    """Ensure a booking status transition is permitted by the state machine."""
    allowed_next = ALLOWED_STATUS_TRANSITIONS.get(current_status, set())
    if new_status not in allowed_next:
        raise InvalidBookingTransitionError(
            f"Cannot transition booking from '{current_status.value}' to '{new_status.value}'"
        )


async def _commit_transaction(db: AsyncSession) -> None:
    """Commit the current transaction and roll back on any failure."""
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        raise


async def _fetch_booking_with_relations(
    db: AsyncSession,
    booking_id: uuid.UUID,
    *,
    include_customer: bool = False,
) -> Booking:
    """Load a booking by ID with eager-loaded service (and optionally customer)."""
    options = [joinedload(Booking.service)]
    if include_customer:
        options.append(joinedload(Booking.customer))

    stmt = select(Booking).options(*options).where(Booking.id == booking_id)
    booking = (await db.execute(stmt)).unique().scalar_one_or_none()
    if booking is None:
        raise BookingNotFoundError()
    return booking


def _build_filtered_bookings_query(
    params: BookingListParams,
    *,
    customer_id: uuid.UUID | None = None,
) -> Select[tuple[Booking]]:
    """Build a filtered base query for customer or admin booking listings."""
    stmt = select(Booking)

    if customer_id is not None:
        stmt = stmt.where(Booking.customer_id == customer_id)

    if params.status is not None:
        stmt = stmt.where(Booking.status == params.status)

    if params.date_from is not None:
        stmt = stmt.where(Booking.scheduled_at >= params.date_from)

    if params.date_to is not None:
        stmt = stmt.where(Booking.scheduled_at <= params.date_to)

    if params.service_id is not None:
        stmt = stmt.where(Booking.service_id == params.service_id)

    return stmt


async def _query_paginated_bookings(
    db: AsyncSession,
    params: BookingListParams,
    *,
    customer_id: uuid.UUID | None = None,
    include_customer: bool = False,
) -> tuple[list[Booking], int, int]:
    """Execute count and paginated eager-loaded fetch for a filtered booking query."""
    base_stmt = _build_filtered_bookings_query(params, customer_id=customer_id)
    count_stmt = select(func.count()).select_from(base_stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    if total == 0:
        return [], 0, 0

    pages = math.ceil(total / params.size)
    offset = (params.page - 1) * params.size

    sort_column = _SORT_COLUMN_MAP[params.sort_by]
    order_clause = (
        sort_column.asc()
        if params.sort_order == SortDirection.ASC
        else sort_column.desc()
    )

    options = [joinedload(Booking.service)]
    if include_customer:
        options.append(joinedload(Booking.customer))

    items_stmt = (
        base_stmt.options(*options)
        .order_by(order_clause, Booking.id.asc())
        .offset(offset)
        .limit(params.size)
    )
    bookings = list((await db.execute(items_stmt)).unique().scalars().all())
    return bookings, total, pages


async def create_booking(
    db: AsyncSession,
    payload: BookingCreate,
    *,
    customer_id: uuid.UUID,
) -> Booking:
    """Create a booking for an active, available service and snapshot its price."""
    service = (
        await db.execute(select(Service).where(Service.id == payload.service_id))
    ).scalar_one_or_none()

    if service is None:
        raise ServiceNotFoundError("Selected service not found")

    if not service.is_active or not service.is_available:
        raise ServiceUnavailableError(
            "Selected service is currently unavailable for booking"
        )

    booking = Booking(
        customer_id=customer_id,
        service_id=service.id,
        scheduled_at=payload.scheduled_at,
        status=BookingStatus.PENDING,
        total_price=service.price,
        notes=payload.notes,
    )
    db.add(booking)
    await _commit_transaction(db)
    return await _fetch_booking_with_relations(db, booking.id)


async def get_booking_by_id(
    db: AsyncSession,
    booking_id: uuid.UUID,
    *,
    current_user_id: uuid.UUID,
    is_admin: bool = False,
) -> Booking:
    """Fetch a single booking, enforcing customer ownership unless caller is admin."""
    booking = await _fetch_booking_with_relations(
        db,
        booking_id,
        include_customer=is_admin,
    )
    if not is_admin and booking.customer_id != current_user_id:
        raise BookingAccessDeniedError()
    return booking


async def list_customer_bookings(
    db: AsyncSession,
    params: BookingListParams,
    *,
    customer_id: uuid.UUID,
) -> PaginatedBookingResponse:
    """Return paginated, filtered, and sorted bookings for a single customer."""
    bookings, total, pages = await _query_paginated_bookings(
        db,
        params,
        customer_id=customer_id,
        include_customer=False,
    )
    return PaginatedBookingResponse(
        items=[BookingResponse.model_validate(booking) for booking in bookings],
        total=total,
        page=params.page,
        size=params.size,
        pages=pages,
    )


async def list_admin_bookings(
    db: AsyncSession,
    params: AdminBookingListParams,
) -> PaginatedAdminBookingResponse:
    """Return paginated, filtered, and sorted bookings across all customers."""
    bookings, total, pages = await _query_paginated_bookings(
        db,
        params,
        customer_id=params.customer_id,
        include_customer=True,
    )
    return PaginatedAdminBookingResponse(
        items=[AdminBookingResponse.model_validate(booking) for booking in bookings],
        total=total,
        page=params.page,
        size=params.size,
        pages=pages,
    )


async def _transition_booking_status(
    db: AsyncSession,
    booking_id: uuid.UUID,
    new_status: BookingStatus,
    *,
    expected_customer_id: uuid.UUID | None = None,
    include_customer: bool = False,
) -> Booking:
    """Lock a booking row, validate optional ownership and state transition, and commit."""
    try:
        stmt = select(Booking).where(Booking.id == booking_id).with_for_update()
        booking = (await db.execute(stmt)).scalar_one_or_none()
        if booking is None:
            raise BookingNotFoundError()

        if (
            expected_customer_id is not None
            and booking.customer_id != expected_customer_id
        ):
            raise BookingAccessDeniedError(
                "You do not have permission to cancel this booking"
            )

        validate_status_transition(booking.status, new_status)
        booking.status = new_status
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    return await _fetch_booking_with_relations(
        db,
        booking_id,
        include_customer=include_customer,
    )


async def cancel_booking(
    db: AsyncSession,
    booking_id: uuid.UUID,
    *,
    customer_id: uuid.UUID,
) -> Booking:
    """Cancel an eligible personal booking (PENDING or CONFIRMED) owned by the customer."""
    return await _transition_booking_status(
        db,
        booking_id,
        BookingStatus.CANCELLED,
        expected_customer_id=customer_id,
        include_customer=False,
    )


async def update_booking_status(
    db: AsyncSession,
    booking_id: uuid.UUID,
    new_status: BookingStatus,
) -> Booking:
    """Update a booking's status as an admin, enforcing the state machine."""
    return await _transition_booking_status(
        db,
        booking_id,
        new_status,
        expected_customer_id=None,
        include_customer=True,
    )

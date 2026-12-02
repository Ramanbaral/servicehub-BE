import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_roles
from app.models.booking import Booking
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.booking import (
    AdminBookingListParams,
    AdminBookingResponse,
    BookingStatusUpdate,
    PaginatedAdminBookingResponse,
)
from app.services import booking_service

router = APIRouter(prefix="/admin/bookings", tags=["Admin Bookings"])


@router.get(
    "",
    response_model=PaginatedAdminBookingResponse,
    status_code=status.HTTP_200_OK,
)
async def list_all_bookings(
    params: Annotated[AdminBookingListParams, Query()],
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> PaginatedAdminBookingResponse:
    """List all customer bookings with filtering, sorting, and pagination (admin only)."""
    return await booking_service.list_admin_bookings(db, params)


@router.patch(
    "/{booking_id}/status",
    response_model=AdminBookingResponse,
    status_code=status.HTTP_200_OK,
)
async def update_booking_status(
    booking_id: uuid.UUID,
    payload: BookingStatusUpdate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> Booking:
    """Transition a booking's status using the allowed state machine (admin only)."""
    return await booking_service.update_booking_status(
        db,
        booking_id,
        payload.status,
    )

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_roles
from app.models.booking import Booking
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.booking import (
    BookingCreate,
    BookingListParams,
    BookingResponse,
    PaginatedBookingResponse,
)
from app.services import booking_service

router = APIRouter(prefix="/bookings", tags=["Bookings"])


@router.post(
    "",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_booking(
    payload: BookingCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Booking:
    """Create a booking for an active, available service."""
    return await booking_service.create_booking(
        db,
        payload,
        customer_id=current_user.id,
    )


@router.get(
    "",
    response_model=PaginatedBookingResponse,
    status_code=status.HTTP_200_OK,
)
async def list_my_bookings(
    params: Annotated[BookingListParams, Query()],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> PaginatedBookingResponse:
    """View the authenticated user's booking history with filtering, sorting, and pagination."""
    return await booking_service.list_customer_bookings(
        db,
        params,
        customer_id=current_user.id,
    )


@router.get(
    "/{booking_id}",
    response_model=BookingResponse,
    status_code=status.HTTP_200_OK,
)
async def get_booking(
    booking_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_roles([UserRole.CUSTOMER, UserRole.ADMIN])
    ),
) -> Booking:
    """Retrieve a single booking (customers may only view their own; admins may view any)."""
    return await booking_service.get_booking_by_id(
        db,
        booking_id,
        current_user_id=current_user.id,
        is_admin=(current_user.role == UserRole.ADMIN),
    )


@router.patch(
    "/{booking_id}/cancel",
    response_model=BookingResponse,
    status_code=status.HTTP_200_OK,
)
async def cancel_booking(
    booking_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Booking:
    """Cancel an eligible personal booking (PENDING or CONFIRMED)."""
    return await booking_service.cancel_booking(
        db,
        booking_id,
        customer_id=current_user.id,
    )

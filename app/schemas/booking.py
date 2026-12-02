import enum
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from app.models.enums import BookingStatus
from app.schemas.service import SortDirection


class BookingSortField(str, enum.Enum):
    SCHEDULED_AT = "scheduled_at"
    CREATED_AT = "created_at"
    TOTAL_PRICE = "total_price"


def _normalize_optional_notes(value: str | None) -> str | None:
    """Strip surrounding whitespace from notes, converting blank strings to None."""
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped else None


def _ensure_aware_utc(value: datetime | None) -> datetime | None:
    """Attach UTC tzinfo when a query-parameter datetime is naive."""
    if value is None:
        return None
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=timezone.utc)
    return value


class BookingCreate(BaseModel):
    service_id: uuid.UUID
    scheduled_at: datetime
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("scheduled_at")
    @classmethod
    def validate_scheduled_at(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("scheduled_at must include timezone information")
        if value <= datetime.now(timezone.utc):
            raise ValueError("scheduled_at must be in the future")
        return value

    @field_validator("notes", mode="before")
    @classmethod
    def normalize_notes(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            return _normalize_optional_notes(value)
        return value


class BookingStatusUpdate(BaseModel):
    status: BookingStatus


class BookingServiceSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    category: str | None
    price: Decimal


class BookingCustomerSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    scheduled_at: datetime
    status: BookingStatus
    total_price: Decimal
    notes: str | None
    created_at: datetime
    updated_at: datetime
    service: BookingServiceSummary


class AdminBookingResponse(BookingResponse):
    customer: BookingCustomerSummary


class PaginatedBookingResponse(BaseModel):
    items: list[BookingResponse]
    total: int
    page: int
    size: int
    pages: int


class PaginatedAdminBookingResponse(BaseModel):
    items: list[AdminBookingResponse]
    total: int
    page: int
    size: int
    pages: int


class BookingListParams(BaseModel):
    status: BookingStatus | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    service_id: uuid.UUID | None = None
    sort_by: BookingSortField = BookingSortField.CREATED_AT
    sort_order: SortDirection = SortDirection.DESC
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)

    @field_validator("date_from", "date_to", mode="after")
    @classmethod
    def normalize_date_filters(cls, value: datetime | None) -> datetime | None:
        return _ensure_aware_utc(value)

    @model_validator(mode="after")
    def validate_date_range(self) -> "BookingListParams":
        if (
            self.date_from is not None
            and self.date_to is not None
            and self.date_from > self.date_to
        ):
            raise ValueError("date_from cannot be greater than date_to")
        return self


class AdminBookingListParams(BookingListParams):
    customer_id: uuid.UUID | None = None

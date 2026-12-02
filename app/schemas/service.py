import enum
import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ServiceSortField(str, enum.Enum):
    PRICE = "price"
    NAME = "name"
    CREATED_AT = "created_at"


class SortDirection(str, enum.Enum):
    ASC = "asc"
    DESC = "desc"


def _normalize_required_text(
    value: str | None,
    *,
    field_name: str,
    min_length: int = 1,
) -> str | None:
    """Strip surrounding whitespace and ensure a provided string meets min_length."""
    if value is None:
        return None
    stripped = value.strip()
    if len(stripped) < min_length:
        if min_length == 1:
            raise ValueError(f"{field_name} must not be blank")
        raise ValueError(
            f"{field_name} must be at least {min_length} characters after trimming whitespace"
        )
    return stripped


def _normalize_optional_text(value: str | None) -> str | None:
    """Strip surrounding whitespace from optional text, converting blank strings to None."""
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped else None


class ServiceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=1)
    category: str | None = Field(default=None, max_length=100)
    price: Decimal = Field(ge=Decimal("0"), max_digits=10, decimal_places=2)
    duration_minutes: int = Field(default=60, gt=0)
    is_available: bool = True

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if isinstance(value, str):
            normalized = _normalize_required_text(
                value, field_name="Service name", min_length=2
            )
            assert normalized is not None
            return normalized
        return value

    @field_validator("description", mode="before")
    @classmethod
    def validate_description(cls, value: str) -> str:
        if isinstance(value, str):
            normalized = _normalize_required_text(
                value, field_name="Service description", min_length=1
            )
            assert normalized is not None
            return normalized
        return value

    @field_validator("category", mode="before")
    @classmethod
    def validate_category(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            return _normalize_optional_text(value)
        return value


class ServiceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, min_length=1)
    category: str | None = Field(default=None, max_length=100)
    price: Decimal | None = Field(
        default=None, ge=Decimal("0"), max_digits=10, decimal_places=2
    )
    duration_minutes: int | None = Field(default=None, gt=0)
    is_available: bool | None = None
    is_active: bool | None = None

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            return _normalize_required_text(
                value, field_name="Service name", min_length=2
            )
        return value

    @field_validator("description", mode="before")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            return _normalize_required_text(
                value, field_name="Service description", min_length=1
            )
        return value

    @field_validator("category", mode="before")
    @classmethod
    def validate_category(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            return _normalize_optional_text(value)
        return value

    @model_validator(mode="after")
    def reject_explicit_nulls_for_required_columns(self) -> "ServiceUpdate":
        non_nullable_fields = (
            "name",
            "description",
            "price",
            "duration_minutes",
            "is_available",
            "is_active",
        )
        for field_name in non_nullable_fields:
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


class ServiceListParams(BaseModel):
    search: str | None = Field(default=None, max_length=120)
    category: str | None = Field(default=None, max_length=100)
    min_price: Decimal | None = Field(
        default=None, ge=Decimal("0"), max_digits=10, decimal_places=2
    )
    max_price: Decimal | None = Field(
        default=None, ge=Decimal("0"), max_digits=10, decimal_places=2
    )
    is_available: bool | None = None
    is_active: bool | None = None
    sort_by: ServiceSortField = ServiceSortField.CREATED_AT
    sort_order: SortDirection = SortDirection.DESC
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)

    @field_validator("search", "category", mode="before")
    @classmethod
    def strip_optional_filters(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            return _normalize_optional_text(value)
        return value

    @model_validator(mode="after")
    def validate_price_range(self) -> "ServiceListParams":
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
        ):
            raise ValueError("min_price cannot be greater than max_price")
        return self


class ServiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_by: uuid.UUID
    name: str
    description: str
    category: str | None
    price: Decimal
    duration_minutes: int
    is_available: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PaginatedServiceResponse(BaseModel):
    items: list[ServiceResponse]
    total: int
    page: int
    size: int
    pages: int

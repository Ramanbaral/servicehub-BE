import math
import uuid
from typing import Any

from sqlalchemy import Select, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ServiceAlreadyExistsError,
    ServiceInUseError,
    ServiceNotFoundError,
)
from app.models.service import Service
from app.schemas.service import (
    PaginatedServiceResponse,
    ServiceCreate,
    ServiceListParams,
    ServiceResponse,
    ServiceSortField,
    ServiceUpdate,
    SortDirection,
)

_SORT_COLUMN_MAP: dict[ServiceSortField, Any] = {
    ServiceSortField.PRICE: Service.price,
    ServiceSortField.NAME: Service.name,
    ServiceSortField.CREATED_AT: Service.created_at,
}


def _escape_ilike(term: str) -> str:
    """Escape SQL LIKE wildcards so search strings match literally."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _is_unique_violation(exc: IntegrityError) -> bool:
    """Check whether an IntegrityError originated from a unique constraint violation."""
    orig = exc.orig
    sqlstate = getattr(orig, "sqlstate", None)
    if sqlstate == "23505":
        return True
    message = str(orig).lower()
    return "uq_services_name" in message or "unique constraint" in message


def _is_foreign_key_violation(exc: IntegrityError) -> bool:
    """Check whether an IntegrityError originated from a foreign key constraint."""
    orig = exc.orig
    sqlstate = getattr(orig, "sqlstate", None)
    if sqlstate == "23503":
        return True
    message = str(orig).lower()
    return "foreign key" in message or "bookings_service_id_fkey" in message


async def _commit_transaction(
    db: AsyncSession,
    instance: Service | None = None,
    *,
    on_delete: bool = False,
) -> None:
    """Commit the current transaction with explicit rollback and domain error mapping."""
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        if on_delete and _is_foreign_key_violation(exc):
            raise ServiceInUseError() from exc
        if _is_unique_violation(exc):
            raise ServiceAlreadyExistsError() from exc
        raise
    except Exception:
        await db.rollback()
        raise

    if instance is not None:
        await db.refresh(instance)


async def _ensure_unique_service_name(
    db: AsyncSession,
    name: str,
    *,
    exclude_service_id: uuid.UUID | None = None,
) -> None:
    """Ensure no other service uses the same name (case-insensitive)."""
    stmt = select(Service.id).where(func.lower(Service.name) == name.lower())
    if exclude_service_id is not None:
        stmt = stmt.where(Service.id != exclude_service_id)

    existing_id = (await db.execute(stmt)).scalar_one_or_none()
    if existing_id is not None:
        raise ServiceAlreadyExistsError(
            f"A service named '{name}' already exists"
        )


def _build_filtered_services_query(
    params: ServiceListParams,
    *,
    is_admin: bool,
) -> Select[tuple[Service]]:
    """Construct a single filtered base query enforcing role visibility and filters."""
    stmt = select(Service)

    if is_admin:
        if params.is_active is not None:
            stmt = stmt.where(Service.is_active.is_(params.is_active))
        if params.is_available is not None:
            stmt = stmt.where(Service.is_available.is_(params.is_available))
    else:
        stmt = stmt.where(Service.is_active.is_(True))
        effective_is_available = (
            True if params.is_available is None else params.is_available
        )
        stmt = stmt.where(Service.is_available.is_(effective_is_available))

    if params.search:
        pattern = f"%{_escape_ilike(params.search)}%"
        stmt = stmt.where(
            or_(
                Service.name.ilike(pattern, escape="\\"),
                Service.description.ilike(pattern, escape="\\"),
            )
        )

    if params.category:
        stmt = stmt.where(func.lower(Service.category) == params.category.lower())

    if params.min_price is not None:
        stmt = stmt.where(Service.price >= params.min_price)

    if params.max_price is not None:
        stmt = stmt.where(Service.price <= params.max_price)

    return stmt


async def create_service(
    db: AsyncSession,
    payload: ServiceCreate,
    *,
    created_by: uuid.UUID,
) -> Service:
    """Create and persist a new service after validating name uniqueness."""
    await _ensure_unique_service_name(db, payload.name)

    service = Service(
        created_by=created_by,
        name=payload.name,
        description=payload.description,
        category=payload.category,
        price=payload.price,
        duration_minutes=payload.duration_minutes,
        is_available=payload.is_available,
        is_active=True,
    )
    db.add(service)
    await _commit_transaction(db, service)
    return service


async def get_service_by_id(
    db: AsyncSession,
    service_id: uuid.UUID,
    *,
    is_admin: bool = False,
) -> Service:
    """Fetch a single service by ID, hiding inactive services from non-admins."""
    stmt = select(Service).where(Service.id == service_id)
    if not is_admin:
        stmt = stmt.where(Service.is_active.is_(True))

    service = (await db.execute(stmt)).scalar_one_or_none()
    if service is None:
        raise ServiceNotFoundError()
    return service


async def list_services(
    db: AsyncSession,
    params: ServiceListParams,
    *,
    is_admin: bool = False,
) -> PaginatedServiceResponse:
    """Return paginated, filtered, and sorted services using a single base query."""
    base_stmt = _build_filtered_services_query(params, is_admin=is_admin)
    count_stmt = select(func.count()).select_from(base_stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    if total == 0:
        return PaginatedServiceResponse(
            items=[],
            total=0,
            page=params.page,
            size=params.size,
            pages=0,
        )

    pages = math.ceil(total / params.size)
    offset = (params.page - 1) * params.size

    sort_column = _SORT_COLUMN_MAP[params.sort_by]
    order_clause = (
        sort_column.asc()
        if params.sort_order == SortDirection.ASC
        else sort_column.desc()
    )
    items_stmt = (
        base_stmt.order_by(order_clause, Service.id.asc())
        .offset(offset)
        .limit(params.size)
    )
    services = (await db.execute(items_stmt)).scalars().all()

    return PaginatedServiceResponse(
        items=[ServiceResponse.model_validate(service) for service in services],
        total=total,
        page=params.page,
        size=params.size,
        pages=pages,
    )


async def update_service(
    db: AsyncSession,
    service_id: uuid.UUID,
    payload: ServiceUpdate,
) -> Service:
    """Partially update a service using only fields explicitly supplied by the caller."""
    service = await get_service_by_id(db, service_id, is_admin=True)
    update_data = payload.model_dump(exclude_unset=True)

    if not update_data:
        return service

    if "name" in update_data:
        await _ensure_unique_service_name(
            db,
            update_data["name"],
            exclude_service_id=service.id,
        )

    for field, value in update_data.items():
        setattr(service, field, value)

    await _commit_transaction(db, service)
    return service


async def toggle_service_active(
    db: AsyncSession,
    service_id: uuid.UUID,
) -> Service:
    """Toggle a service's is_active flag and persist the change."""
    service = await get_service_by_id(db, service_id, is_admin=True)
    service.is_active = not service.is_active
    await _commit_transaction(db, service)
    return service


async def delete_service(
    db: AsyncSession,
    service_id: uuid.UUID,
) -> None:
    """Delete a service permanently if it is not referenced by existing bookings."""
    service = await get_service_by_id(db, service_id, is_admin=True)
    await db.delete(service)
    await _commit_transaction(db, on_delete=True)

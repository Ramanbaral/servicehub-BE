import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_roles
from app.models.enums import UserRole
from app.models.service import Service
from app.models.user import User
from app.schemas.service import (
    PaginatedServiceResponse,
    ServiceCreate,
    ServiceListParams,
    ServiceResponse,
    ServiceUpdate,
)
from app.services import service_service

router = APIRouter(prefix="/services", tags=["Services"])


@router.post(
    "",
    response_model=ServiceResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_service(
    payload: ServiceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> Service:
    """Create a new service (admin only)."""
    return await service_service.create_service(
        db,
        payload,
        created_by=current_user.id,
    )


@router.get(
    "",
    response_model=PaginatedServiceResponse,
    status_code=status.HTTP_200_OK,
)
async def list_services(
    params: Annotated[ServiceListParams, Query()],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_roles([UserRole.CUSTOMER, UserRole.ADMIN])
    ),
) -> PaginatedServiceResponse:
    """Browse, search, filter, sort, and paginate services."""
    is_admin = current_user.role == UserRole.ADMIN
    return await service_service.list_services(
        db,
        params,
        is_admin=is_admin,
    )


@router.get(
    "/{service_id}",
    response_model=ServiceResponse,
    status_code=status.HTTP_200_OK,
)
async def get_service(
    service_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_roles([UserRole.CUSTOMER, UserRole.ADMIN])
    ),
) -> Service:
    """Retrieve a single service by ID (inactive services hidden from customers)."""
    is_admin = current_user.role == UserRole.ADMIN
    return await service_service.get_service_by_id(
        db,
        service_id,
        is_admin=is_admin,
    )


@router.patch(
    "/{service_id}",
    response_model=ServiceResponse,
    status_code=status.HTTP_200_OK,
)
async def update_service(
    service_id: uuid.UUID,
    payload: ServiceUpdate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> Service:
    """Partially update service details, pricing, availability, or active status."""
    return await service_service.update_service(db, service_id, payload)


@router.patch(
    "/{service_id}/toggle-active",
    response_model=ServiceResponse,
    status_code=status.HTTP_200_OK,
)
async def toggle_service_active(
    service_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> Service:
    """Toggle a service's is_active flag (admin only)."""
    return await service_service.toggle_service_active(db, service_id)


@router.delete(
    "/{service_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_service(
    service_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> Response:
    """Permanently delete a service (admin only)."""
    await service_service.delete_service(db, service_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

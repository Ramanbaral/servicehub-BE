from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import require_roles, get_current_user
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.auth import (
    MessageResponse,
    UserLogin,
    UserProfileResponse,
    UserRegister,
)
from app.services.auth import (
    authenticate_user,
    build_access_token_for_user,
    register_user,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=UserProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    payload: UserRegister,
    db: AsyncSession = Depends(get_db),
) -> User:
    """Register a new customer account."""
    return await register_user(db, payload)


@router.post(
    "/login",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
)
async def login(
    payload: UserLogin,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> User:
    """Authenticate credentials and issue an HttpOnly JWT cookie."""
    user = await authenticate_user(db, payload)
    access_token = build_access_token_for_user(user)

    response.set_cookie(
        key=settings.cookie_name,
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
        domain=settings.cookie_domain,
    )
    return user


@router.post(
    "/signout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
async def signout(response: Response) -> MessageResponse:
    """Clear the authentication cookie to sign the user out."""
    response.delete_cookie(
        key=settings.cookie_name,
        path="/",
        domain=settings.cookie_domain,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
    )
    return MessageResponse(message="Signed out successfully")


@router.get(
    "/me",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
)
async def read_current_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Return the authenticated active user's profile."""
    return current_user


@router.get(
    "/admin-check",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
async def admin_check(
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> MessageResponse:
    """Example admin-only endpoint verifying RBAC role enforcement."""
    return MessageResponse(message=f"Admin access verified for {current_user.email}")

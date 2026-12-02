import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import EmailAlreadyExistsError, InvalidCredentialsError
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.auth import UserLogin, UserRegister


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    """Fetch a user by normalized email address."""
    normalized_email = email.strip().lower()
    result = await db.execute(select(User).where(User.email == normalized_email))
    return result.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, user_id: uuid.UUID) -> User | None:
    """Fetch a user by primary key UUID."""
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def register_user(db: AsyncSession, payload: UserRegister) -> User:
    """Register a new customer account with a hashed password."""
    existing_user = await get_user_by_email(db, str(payload.email))
    if existing_user is not None:
        raise EmailAlreadyExistsError()

    user = User(
        email=str(payload.email).lower(),
        password=hash_password(payload.password),
        full_name=payload.full_name,
        role=UserRole.CUSTOMER,
    )
    db.add(user)

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise EmailAlreadyExistsError() from exc

    await db.refresh(user)
    return user


async def authenticate_user(db: AsyncSession, payload: UserLogin) -> User:
    """Verify email and password, returning the user or raising InvalidCredentialsError."""
    user = await get_user_by_email(db, str(payload.email))
    if user is None:
        verify_password(payload.password, DUMMY_PASSWORD_HASH)
        raise InvalidCredentialsError()

    if not verify_password(payload.password, user.password):
        raise InvalidCredentialsError()

    return user


def build_access_token_for_user(user: User) -> str:
    """Generate a signed JWT access token for an authenticated user."""
    return create_access_token(
        data={
            "sub": str(user.id),
            "role": user.role.value,
        }
    )

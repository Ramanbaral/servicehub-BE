import asyncio
import sys
from pathlib import Path

# Ensure `app.*` imports resolve whether invoked as `python scripts/seed_admin.py`
# or `python -m scripts.seed_admin`.
BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  # Ensure all SQLAlchemy mappers are registered
from app.core.database import SessionLocal, engine
from app.core.security import hash_password
from app.models.enums import UserRole
from app.models.user import User
from app.services.auth import get_user_by_email

ADMIN_FULL_NAME = "Rambo"
ADMIN_EMAIL = "admin@admin.com"
ADMIN_PASSWORD = "admin123"


async def ensure_admin(db: AsyncSession) -> User:
    """Return the initial admin user, creating it if it does not already exist."""
    existing_user = await get_user_by_email(db, ADMIN_EMAIL)
    if existing_user is not None:
        if existing_user.role != UserRole.ADMIN:
            raise RuntimeError(
                f"User '{ADMIN_EMAIL}' exists with role={existing_user.role.value}, "
                "expected ADMIN."
            )
        print(
            f"Admin user '{ADMIN_EMAIL}' already exists "
            f"(id={existing_user.id}, role={existing_user.role.value})."
        )
        return existing_user

    admin_user = User(
        email=ADMIN_EMAIL,
        password=hash_password(ADMIN_PASSWORD),
        full_name=ADMIN_FULL_NAME,
        role=UserRole.ADMIN,
    )
    db.add(admin_user)
    await db.commit()
    await db.refresh(admin_user)
    print(
        f"Created admin user '{admin_user.email}' "
        f"(id={admin_user.id}, full_name={admin_user.full_name!r}, "
        f"role={admin_user.role.value})."
    )
    return admin_user


async def seed_admin() -> None:
    """Create the initial admin user if it does not already exist."""
    try:
        async with SessionLocal() as db:
            await ensure_admin(db)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_admin())

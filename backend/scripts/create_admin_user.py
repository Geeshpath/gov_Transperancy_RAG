"""
One-off CLI to create the first admin user, since there's no open
self-registration endpoint for admin accounts (by design -- ingestion and
corpus management are privileged operations).

Usage:
    python scripts/create_admin_user.py admin@example.com "a-strong-password"
"""
import asyncio
import sys

from passlib.context import CryptContext

sys.path.insert(0, ".")  # allow running from backend/ without installing as a package

from app.db.session import AsyncSessionLocal  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def create_admin(email: str, password: str) -> None:
    async with AsyncSessionLocal() as db:
        user = User(
            email=email,
            hashed_password=_pwd_context.hash(password),
            role=UserRole.ADMIN,
            is_active=True,
        )
        db.add(user)
        await db.commit()
        print(f"Created admin user: {email}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python scripts/create_admin_user.py <email> <password>")
        sys.exit(1)
    asyncio.run(create_admin(sys.argv[1], sys.argv[2]))

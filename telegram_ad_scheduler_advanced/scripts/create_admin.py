import argparse
import asyncio
import logging
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.database.models.models import AdminUser
from app.enums import AdminRole

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("create_admin")

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

async def main():
    parser = argparse.ArgumentParser(description="Create a Super Admin account.")
    parser.add_argument("--username", default="superuser", help="Admin username")
    parser.add_argument("--email", default="admin@domain.com", help="Admin email address")
    parser.add_argument("--password", required=True, help="Admin plain-text password")
    parser.add_argument("--db-url", default="postgresql+asyncpg://postgres:postgres@localhost:5432/telegram_scheduler", help="Database asyncpg URL")
    
    args = parser.parse_args()
    
    password_hash = pwd_context.hash(args.password)
    
    engine = create_async_engine(args.db_url, echo=False)
    async_session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with async_session() as session:
        async with session.begin():
            admin = AdminUser(
                username=args.username,
                email=args.email,
                password_hash=password_hash,
                role=AdminRole.SUPER_ADMIN,
                is_active=True
            )
            session.add(admin)
        logger.info(f"✓ Super Admin user '{args.username}' ({args.email}) successfully created.")
    
    await engine.dispose()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        logger.error(f"Failed to register Admin user: {e}")

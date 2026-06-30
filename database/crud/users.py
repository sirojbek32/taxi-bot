from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from database.models import User

async def get_user_by_telegram_id(session: AsyncSession, telegram_id: int) -> User | None:
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()

async def create_user(session: AsyncSession, telegram_id: int, full_name: str | None = None, phone: str | None = None, role: str = "passenger", language: str = "uz") -> User:
    user = User(
        telegram_id=telegram_id,
        full_name=full_name,
        phone=phone,
        role=role,
        language=language
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user

async def update_user(session: AsyncSession, telegram_id: int, **kwargs) -> User | None:
    user = await get_user_by_telegram_id(session, telegram_id)
    if user:
        for key, value in kwargs.items():
            if hasattr(user, key):
                setattr(user, key, value)
        await session.commit()
        await session.refresh(user)
    return user

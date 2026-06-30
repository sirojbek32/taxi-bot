from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from database.models import Driver, User

async def get_driver_by_user_id(session: AsyncSession, user_id: int) -> Driver | None:
    stmt = select(Driver).where(Driver.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()

async def create_driver(
    session: AsyncSession,
    user_id: int,
    car_model: str,
    car_number: str,
    car_color: str,
    license_photo: str | None = None
) -> Driver:
    driver = Driver(
        user_id=user_id,
        car_model=car_model,
        car_number=car_number,
        car_color=car_color,
        license_photo=license_photo
    )
    session.add(driver)
    await session.commit()
    await session.refresh(driver)
    return driver

async def update_driver(session: AsyncSession, user_id: int, **kwargs) -> Driver | None:
    driver = await get_driver_by_user_id(session, user_id)
    if driver:
        for key, value in kwargs.items():
            if hasattr(driver, key):
                setattr(driver, key, value)
        await session.commit()
        await session.refresh(driver)
    return driver

async def get_online_verified_drivers(session: AsyncSession) -> list[Driver]:
    stmt = select(Driver).where(Driver.is_online == True, Driver.is_verified == True)
    result = await session.execute(stmt)
    return list(result.scalars().all())

import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from database.models import Order

async def create_order(
    session: AsyncSession,
    passenger_id: int,
    from_address: str,
    to_address: str,
    from_lat: float,
    from_lon: float,
    to_lat: float,
    to_lon: float
) -> Order:
    order = Order(
        passenger_id=passenger_id,
        from_address=from_address,
        to_address=to_address,
        from_lat=from_lat,
        from_lon=from_lon,
        to_lat=to_lat,
        to_lon=to_lon,
        status="pending"
    )
    session.add(order)
    await session.commit()
    await session.refresh(order)
    return order

async def get_order_by_id(session: AsyncSession, order_id: int) -> Order | None:
    stmt = select(Order).where(Order.id == order_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()

async def update_order(session: AsyncSession, order_id: int, **kwargs) -> Order | None:
    order = await get_order_by_id(session, order_id)
    if order:
        for key, value in kwargs.items():
            if hasattr(order, key):
                setattr(order, key, value)
        if kwargs.get("status") == "completed":
            order.completed_at = datetime.datetime.utcnow()
        await session.commit()
        await session.refresh(order)
    return order

async def get_passenger_order_history(session: AsyncSession, passenger_id: int) -> list[Order]:
    stmt = select(Order).where(Order.passenger_id == passenger_id).order_by(Order.created_at.desc())
    result = await session.execute(stmt)
    return list(result.scalars().all())

async def get_driver_order_history(session: AsyncSession, driver_id: int) -> list[Order]:
    stmt = select(Order).where(Order.driver_id == driver_id).order_by(Order.created_at.desc())
    result = await session.execute(stmt)
    return list(result.scalars().all())

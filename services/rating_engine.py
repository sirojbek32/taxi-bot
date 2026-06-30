from sqlalchemy.ext.asyncio import AsyncSession
from database.crud.ratings import create_rating
from database.crud.drivers import get_driver_by_user_id, update_driver
from database.crud.users import update_user, get_user_by_telegram_id
from database.models import Rating
from sqlalchemy.future import select
from sqlalchemy import func

async def add_trip_rating(
    session: AsyncSession,
    order_id: int,
    from_user_id: int,
    to_user_id: int,
    score: int,
    comment: str | None = None,
    target_role: str = "driver"
) -> Rating:
    # 1. Create rating
    rating = await create_rating(session, order_id, from_user_id, to_user_id, score, comment)

    # 2. Recalculate average rating for the target
    stmt = select(func.avg(Rating.score), func.count(Rating.id)).where(Rating.to_user_id == to_user_id)
    result = await session.execute(stmt)
    avg_score, total_ratings = result.one()

    # Fallbacks
    avg_score = float(avg_score) if avg_score is not None else 5.0
    total_ratings = int(total_ratings) if total_ratings is not None else 0

    if target_role == "driver":
        # Find driver profile
        driver = await get_driver_by_user_id(session, to_user_id)
        if driver:
            await update_driver(
                session, 
                to_user_id, 
                avg_rating=round(avg_score, 2),
                total_trips=driver.total_trips + 1
            )
    
    return rating

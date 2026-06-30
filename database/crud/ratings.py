from sqlalchemy.ext.asyncio import AsyncSession
from database.models import Rating

async def create_rating(
    session: AsyncSession,
    order_id: int,
    from_user_id: int,
    to_user_id: int,
    score: int,
    comment: str | None = None
) -> Rating:
    rating = Rating(
        order_id=order_id,
        from_user_id=from_user_id,
        to_user_id=to_user_id,
        score=score,
        comment=comment
    )
    session.add(rating)
    await session.commit()
    await session.refresh(rating)
    return rating

from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from database.engine import async_session
from database.crud.users import get_user_by_telegram_id, create_user
from loguru import logger

class UserCheckMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Message | CallbackQuery, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        # Get telegram user
        from_user = event.from_user
        if not from_user:
            return await handler(event, data)

        async with async_session() as session:
            db_user = await get_user_by_telegram_id(session, from_user.id)
            if not db_user:
                # Create a temporary user with default passenger role
                db_user = await create_user(
                    session=session,
                    telegram_id=from_user.id,
                    full_name=from_user.full_name,
                    role="passenger",
                    language="uz"  # default
                )
                logger.info(f"Registered new user: {from_user.id} ({from_user.full_name})")

            if db_user.is_blocked:
                if isinstance(event, Message):
                    await event.answer("Siz bloklangansiz! / Вы заблокированы! / You are blocked!")
                elif isinstance(event, CallbackQuery):
                    await event.answer("Siz bloklangansiz!", show_alert=True)
                return

            # Add to data context
            data["db_user"] = db_user
            data["db_session"] = session

            # Continue execution
            return await handler(event, data)

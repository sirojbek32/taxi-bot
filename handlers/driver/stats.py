from aiogram import Router, F
from aiogram.types import Message
from database.models import User
from database.crud.drivers import get_driver_by_user_id
from database.engine import async_session
from utils.texts import texts

router = Router()

@router.message(F.text == "Mening statistikam 📊")
@router.message(F.text == "Моя статистика 📊")
@router.message(F.text == "My statistics 📊")
async def view_stats(message: Message, db_user: User):
    async with async_session() as session:
        driver = await get_driver_by_user_id(session, db_user.id)
        
    if not driver:
        await message.answer("Siz haydovchi sifatida ro'yxatdan o'tmagansiz.")
        return

    # Check rank/badge based on trips
    if driver.total_trips >= 50:
        badge = "🥇 Top haydovchi (Top Driver)"
    elif driver.total_trips >= 15:
        badge = "🥈 Ishonchli (Reliable)"
    else:
        badge = "🥉 Yangi (New)"

    stats_text = (
        f"📊 Haydovchi Statistikasi / Статистика / Stats:\n\n"
        f"Mashina: {driver.car_color} {driver.car_model} ({driver.car_number})\n"
        f"O'rtacha reyting: {driver.avg_rating} ⭐\n"
        f"Jami safarlar: {driver.total_trips}\n"
        f"Darajangiz: {badge}\n"
    )
    await message.answer(stats_text)

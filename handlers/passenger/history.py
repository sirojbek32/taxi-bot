from aiogram import Router, F
from aiogram.types import Message
from database.models import User
from database.crud.orders import get_passenger_order_history, get_driver_order_history
from database.engine import async_session
from utils.texts import texts

router = Router()

@router.message(F.text == "Safarlar tarixi 📜")
@router.message(F.text == "История поездок 📜")
@router.message(F.text == "Trip history 📜")
async def view_history(message: Message, db_user: User):
    async with async_session() as session:
        if db_user.role == "driver":
            from database.crud.drivers import get_driver_by_user_id
            driver = await get_driver_by_user_id(session, db_user.id)
            orders = await get_driver_order_history(session, driver.id) if driver else []
        else:
            orders = await get_passenger_order_history(session, db_user.id)

    if not orders:
        await message.answer("Safarlar tarixi mavjud emas. / История поездок пуста. / Trip history is empty.")
        return

    history_text = "📜 Oxirgi safarlaringiz / Последние поездки / Recent trips:\n\n"
    for order in orders[:5]:
        history_text += (
            f"ID: {order.id}\n"
            f"Qayerdan: {order.from_address}\n"
            f"Qayerga: {order.to_address}\n"
            f"Status: {order.status}\n"
            f"Sana: {order.created_at.strftime('%Y-%m-%d %H:%M')}\n"
            "-----------------\n"
        )
    await message.answer(history_text)

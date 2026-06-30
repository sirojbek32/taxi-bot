from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from database.models import User
from database.crud.orders import create_order, get_order_by_id, update_order
from database.crud.users import get_user_by_telegram_id
from database.engine import async_session
from keyboards.inline import order_confirm_keyboard, driver_match_keyboard, rating_keyboard
from keyboards.reply import passenger_main_menu
from keyboards.callback_data import OrderActionCallback, RatingCallback
from states.passenger_states import PassengerOrder
from utils.texts import texts
from services.matching import find_closest_drivers
from services.rating_engine import add_trip_rating
from loguru import logger

router = Router()

@router.message(F.text == "Buyurtma berish 📍")
@router.message(F.text == "Заказать такси 📍")
@router.message(F.text == "Order taxi 📍")
async def start_order(message: Message, state: FSMContext, db_user: User):
    await state.set_state(PassengerOrder.waiting_from_address)
    await message.answer(texts.get("order_from", db_user.language))

@router.message(PassengerOrder.waiting_from_address)
async def process_from_address(message: Message, state: FSMContext, db_user: User):
    # Check if location was sent
    if message.location:
        from_lat = message.location.latitude
        from_lon = message.location.longitude
        from_address = f"📍 {from_lat}, {from_lon}"
    else:
        from_lat = 41.311081  # Default Tashkent center
        from_lon = 69.240562
        from_address = message.text

    await state.update_data(
        from_address=from_address,
        from_lat=from_lat,
        from_lon=from_lon
    )
    await state.set_state(PassengerOrder.waiting_to_address)
    await message.answer(texts.get("order_to", db_user.language))

@router.message(PassengerOrder.waiting_to_address)
async def process_to_address(message: Message, state: FSMContext, db_user: User):
    if message.location:
        to_lat = message.location.latitude
        to_lon = message.location.longitude
        to_address = f"📍 {to_lat}, {to_lon}"
    else:
        to_lat = 41.311081
        to_lon = 69.240562
        to_address = message.text

    data = await state.get_data()
    async with async_session() as session:
        # Create order in pending state
        order = await create_order(
            session=session,
            passenger_id=db_user.id,
            from_address=data["from_address"],
            to_address=to_address,
            from_lat=data["from_lat"],
            from_lon=data["from_lon"],
            to_lat=to_lat,
            to_lon=to_lon
        )
        order_id = order.id

    await state.update_data(order_id=order_id, to_address=to_address, to_lat=to_lat, to_lon=to_lon)
    await state.set_state(PassengerOrder.confirming_order)
    
    confirm_text = texts.get(
        "order_confirm", 
        db_user.language, 
        **{"from": data["from_address"], "to": to_address}
    )
    await message.answer(confirm_text, reply_markup=order_confirm_keyboard(db_user.language, order_id))

@router.callback_query(OrderActionCallback.filter(F.action == "confirm"))
async def confirm_order(callback: CallbackQuery, callback_data: OrderActionCallback, state: FSMContext, db_user: User, bot: Bot):
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    cancel_btn = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=texts.get("btn_cancel", db_user.language), callback_data=OrderActionCallback(action="cancel", order_id=callback_data.order_id).pack())
    ]])
    await callback.message.edit_text(texts.get("order_searching", db_user.language), reply_markup=cancel_btn)
    
    data = await state.get_data()
    
    async with async_session() as session:
        # Find closest drivers
        closest_drivers = await find_closest_drivers(session, data["from_lat"], data["from_lon"])
        
        if not closest_drivers:
            await callback.message.edit_text(texts.get("no_drivers_found", db_user.language))
            await update_order(session, callback_data.order_id, status="cancelled")
            await state.clear()
            return

        # Alert the drivers
        alerted_any = False
        for driver, dist in closest_drivers:
            try:
                # Find driver user telegram ID
                # We need user details of driver
                from database.models import User as DBUser
                from sqlalchemy import select
                driver_user = (await session.execute(select(DBUser).where(DBUser.id == driver.user_id))).scalar_one()
                
                from_display = f"<a href='https://www.google.com/maps/search/?api=1&query={data['from_lat']},{data['from_lon']}'>📍 Xaritada ko'rish</a>" if "📍" in data["from_address"] else data["from_address"]
                to_display = f"<a href='https://www.google.com/maps/search/?api=1&query={data.get('to_lat', data['from_lat'])},{data.get('to_lon', data['from_lon'])}'>📍 Xaritada ko'rish</a>" if "📍" in data["to_address"] else data["to_address"]

                alert_text = texts.get(
                    "new_order_alert", 
                    driver_user.language, 
                    **{"from": from_display, "to": to_display, "distance": dist}
                )
                
                await bot.send_message(
                    chat_id=driver_user.telegram_id,
                    text=alert_text,
                    parse_mode="HTML",
                    reply_markup=driver_match_keyboard(driver_user.language, callback_data.order_id)
                )
                alerted_any = True
            except Exception as e:
                logger.error(f"Failed to send order notification to driver user {driver.user_id}: {e}")

        if not alerted_any:
            await callback.message.edit_text(texts.get("no_drivers_found", db_user.language))
            await update_order(session, callback_data.order_id, status="cancelled")
            await state.clear()
            
    await callback.answer()

@router.callback_query(OrderActionCallback.filter(F.action == "cancel"))
async def cancel_order(callback: CallbackQuery, callback_data: OrderActionCallback, state: FSMContext, db_user: User):
    async with async_session() as session:
        await update_order(session, callback_data.order_id, status="cancelled")
    
    await callback.message.edit_text(texts.get("order_cancelled", db_user.language))
    await state.clear()
    await callback.answer()

@router.callback_query(RatingCallback.filter(F.target_role == "driver"))
async def rate_driver(callback: CallbackQuery, callback_data: RatingCallback, state: FSMContext, db_user: User):
    async with async_session() as session:
        order = await get_order_by_id(session, callback_data.order_id)
        if order:
            # We find driver user_id
            from database.models import Driver as DBDriver
            from sqlalchemy import select
            driver = (await session.execute(select(DBDriver).where(DBDriver.id == order.driver_id))).scalar_one()
            
            await add_trip_rating(
                session=session,
                order_id=callback_data.order_id,
                from_user_id=db_user.id,
                to_user_id=driver.user_id,
                score=callback_data.score,
                comment=None,
                target_role="driver"
            )
            
    await callback.message.delete()
    await callback.message.answer(texts.get("rate_thanks", db_user.language))
    await state.clear()
    await callback.answer()

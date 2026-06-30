from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from database.models import User, Driver, Order
from database.crud.drivers import get_driver_by_user_id, create_driver, update_driver
from database.crud.orders import get_order_by_id, update_order
from database.crud.users import update_user
from database.engine import async_session
from keyboards.reply import driver_main_menu, passenger_main_menu
from keyboards.inline import driver_match_keyboard, rating_keyboard
from keyboards.callback_data import OrderActionCallback, RatingCallback
from states.driver_states import DriverRegistration, DriverState
from services.rating_engine import add_trip_rating
from utils.texts import texts
from sqlalchemy import select

router = Router()

# Registration start
@router.message(F.text == "Haydovchi sifatida ro'yxatdan o'tish 🚗")
@router.message(F.text == "Register as driver 🚗")
@router.message(F.text == "Зарегистрироваться как водитель 🚗")
async def driver_reg_start(message: Message, state: FSMContext, db_user: User):
    async with async_session() as session:
        driver = await get_driver_by_user_id(session, db_user.id)
        if driver:
            if driver.is_verified:
                await message.answer(
                    texts.get("main_menu_driver", db_user.language),
                    reply_markup=driver_main_menu(db_user.language, driver.is_online)
                )
                return
            else:
                await message.answer(texts.get("driver_not_verified", db_user.language))
                return

    await state.set_state(DriverRegistration.waiting_for_car_model)
    await message.answer(texts.get("driver_registration_start", db_user.language))

@router.message(DriverRegistration.waiting_for_car_model)
async def process_car_model(message: Message, state: FSMContext, db_user: User):
    await state.update_data(car_model=message.text)
    await state.set_state(DriverRegistration.waiting_for_car_number)
    await message.answer(texts.get("enter_car_number", db_user.language))

@router.message(DriverRegistration.waiting_for_car_number)
async def process_car_number(message: Message, state: FSMContext, db_user: User):
    await state.update_data(car_number=message.text)
    await state.set_state(DriverRegistration.waiting_for_car_color)
    await message.answer(texts.get("enter_car_color", db_user.language))

@router.message(DriverRegistration.waiting_for_car_color)
async def process_car_color(message: Message, state: FSMContext, db_user: User):
    await state.update_data(car_color=message.text)
    await state.set_state(DriverRegistration.waiting_for_license_photo)
    await message.answer(texts.get("send_license", db_user.language))

@router.message(DriverRegistration.waiting_for_license_photo, F.photo)
async def process_license_photo(message: Message, state: FSMContext, db_user: User):
    photo = message.photo[-1].file_id
    data = await state.get_data()

    async with async_session() as session:
        # Create driver profile, auto verify for quick MVP testability, normally is_verified=False
        driver = await create_driver(
            session=session,
            user_id=db_user.id,
            car_model=data["car_model"],
            car_number=data["car_number"],
            car_color=data["car_color"],
            license_photo=photo
        )
        # Simulator auto-verifying driver
        await update_driver(session, db_user.id, is_verified=True, is_online=True)
        # Upgrade role
        await update_user(session, db_user.telegram_id, role="driver")

    await state.clear()
    await message.answer(
        texts.get("registration_complete", db_user.language),
        reply_markup=driver_main_menu(db_user.language, True)
    )

# Status toggle
@router.message(F.text == "Holatni o'zgartirish 🔄")
@router.message(F.text == "Изменить статус 🔄")
@router.message(F.text == "Change status 🔄")
async def toggle_driver_status(message: Message, state: FSMContext, db_user: User):
    async with async_session() as session:
        driver = await get_driver_by_user_id(session, db_user.id)
        if not driver:
            await state.set_state(DriverRegistration.waiting_for_car_model)
            await message.answer(texts.get("driver_registration_start", db_user.language))
            return

        new_status = not driver.is_online
        # Update online state and seed default coordinates for MVP testing
        await update_driver(session, db_user.id, is_online=new_status, current_lat=41.311081, current_lon=69.240562)
        
        reply_text = texts.get("status_online" if new_status else "status_offline", db_user.language)
        await message.answer(reply_text, reply_markup=driver_main_menu(db_user.language, new_status))

# Accept order
@router.callback_query(OrderActionCallback.filter(F.action == "accept"))
async def driver_accept_order(callback: CallbackQuery, callback_data: OrderActionCallback, state: FSMContext, db_user: User, bot: Bot):
    async with async_session() as session:
        order = await get_order_by_id(session, callback_data.order_id)
        if not order or order.status != "pending":
            await callback.answer("Buyurtma allaqachon qabul qilingan yoki bekor qilingan.", show_alert=True)
            await callback.message.delete()
            return

        driver = await get_driver_by_user_id(session, db_user.id)
        if not driver:
            await callback.answer("Siz haydovchi emassiz.", show_alert=True)
            return

        # Update order with driver ID and set accepted status
        await update_order(session, callback_data.order_id, driver_id=driver.id, status="accepted")
        
        # Get passenger details
        from database.models import User as DBUser
        passenger = (await session.execute(select(DBUser).where(DBUser.id == order.passenger_id))).scalar_one()

    # Inform driver
    await callback.message.edit_text(f"Buyurtma qabul qilindi! Yo'lovchi tel: {passenger.phone}. Safar yakunlanganda 'Tugatish' ni bosing.")
    # Add complete order button for driver
    complete_keyboard = rating_keyboard(db_user.language, order.id, "passenger")
    # Actually wait, we can append a custom Inline button for Complete
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    complete_btn = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="Safar yakunlandi 🏁", callback_data=OrderActionCallback(action="complete", order_id=order.id).pack())
    ]])
    await callback.message.answer("Safar jarayoni boshlandi.", reply_markup=complete_btn)

    # Inform passenger
    passenger_text = texts.get(
        "order_accepted",
        passenger.language,
        **{
            "driver_name": db_user.full_name or "Haydovchi",
            "car_color": driver.car_color,
            "car_model": driver.car_model,
            "car_number": driver.car_number,
            "driver_phone": db_user.phone or "Noma'lum"
        }
    )
    await bot.send_message(chat_id=passenger.telegram_id, text=passenger_text)
    await callback.answer()

# Decline order
@router.callback_query(OrderActionCallback.filter(F.action == "decline"))
async def driver_decline_order(callback: CallbackQuery, callback_data: OrderActionCallback, state: FSMContext, db_user: User):
    await callback.message.delete()
    await callback.answer()

# Complete order
@router.callback_query(OrderActionCallback.filter(F.action == "complete"))
async def complete_order(callback: CallbackQuery, callback_data: OrderActionCallback, state: FSMContext, db_user: User, bot: Bot):
    async with async_session() as session:
        order = await update_order(session, callback_data.order_id, status="completed")
        if order:
            from database.models import User as DBUser
            passenger = (await session.execute(select(DBUser).where(DBUser.id == order.passenger_id))).scalar_one()
            
            # Send rating prompts to both passenger and driver
            await callback.message.delete()
            await callback.message.answer(
                texts.get("order_completed", db_user.language),
                reply_markup=rating_keyboard(db_user.language, order.id, "passenger")
            )

            await bot.send_message(
                chat_id=passenger.telegram_id,
                text=texts.get("order_completed", passenger.language),
                reply_markup=rating_keyboard(passenger.language, order.id, "driver")
            )
    await callback.answer()

# Rate passenger callback
@router.callback_query(RatingCallback.filter(F.target_role == "passenger"))
async def rate_passenger(callback: CallbackQuery, callback_data: RatingCallback, state: FSMContext, db_user: User):
    async with async_session() as session:
        order = await get_order_by_id(session, callback_data.order_id)
        if order:
            await add_trip_rating(
                session=session,
                order_id=callback_data.order_id,
                from_user_id=db_user.id,
                to_user_id=order.passenger_id,
                score=callback_data.score,
                comment=None,
                target_role="passenger"
            )
            
    await callback.message.delete()
    await callback.message.answer(texts.get("rate_thanks", db_user.language))
    await callback.answer()

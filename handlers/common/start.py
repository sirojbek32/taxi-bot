from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from database.models import User
from database.crud.users import update_user
from database.engine import async_session
from keyboards.inline import language_keyboard, role_keyboard
from keyboards.reply import phone_share_keyboard, passenger_main_menu, driver_main_menu
from keyboards.callback_data import LanguageCallback, RoleCallback
from states.passenger_states import PassengerRegistration
from utils.texts import texts
from database.crud.drivers import get_driver_by_user_id

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, db_user: User):
    await state.clear()
    await message.answer(
        texts.get("select_lang", db_user.language),
        reply_markup=language_keyboard()
    )

@router.callback_query(LanguageCallback.filter())
async def process_language(callback: CallbackQuery, callback_data: LanguageCallback, state: FSMContext, db_user: User):
    async with async_session() as session:
        db_user = await update_user(session, callback.from_user.id, language=callback_data.code)
    
    await callback.message.delete()
    await callback.message.answer(
        texts.get("welcome", db_user.language),
        reply_markup=role_keyboard(db_user.language)
    )
    await callback.answer()

@router.callback_query(RoleCallback.filter())
async def process_role(callback: CallbackQuery, callback_data: RoleCallback, state: FSMContext, db_user: User):
    async with async_session() as session:
        db_user = await update_user(session, callback.from_user.id, role=callback_data.role)
    
    await callback.message.delete()
    
    # If phone is not registered, ask for it
    if not db_user.phone:
        await state.set_state(PassengerRegistration.waiting_for_phone)
        await callback.message.answer(
            texts.get("share_phone", db_user.language),
            reply_markup=phone_share_keyboard(db_user.language)
        )
    else:
        # Show appropriate main menu
        if db_user.role == "driver":
            driver = await get_driver_by_user_id(session, db_user.id)
            is_online = driver.is_online if driver else False
            await callback.message.answer(
                texts.get("main_menu_driver", db_user.language),
                reply_markup=driver_main_menu(db_user.language, is_online)
            )
        else:
            await callback.message.answer(
                texts.get("main_menu_passenger", db_user.language),
                reply_markup=passenger_main_menu(db_user.language)
            )
    await callback.answer()

@router.message(PassengerRegistration.waiting_for_phone, F.contact)
async def process_phone(message: Message, state: FSMContext, db_user: User):
    phone_number = message.contact.phone_number
    async with async_session() as session:
        db_user = await update_user(session, message.from_user.id, phone=phone_number)
    
    await state.set_state(PassengerRegistration.waiting_for_name)
    await message.answer(texts.get("enter_name", db_user.language))

@router.message(PassengerRegistration.waiting_for_name)
async def process_name(message: Message, state: FSMContext, db_user: User):
    full_name = message.text
    async with async_session() as session:
        db_user = await update_user(session, message.from_user.id, full_name=full_name)
    
    await state.clear()
    await message.answer(texts.get("registration_complete", db_user.language))
    
    if db_user.role == "driver":
        await message.answer(
            texts.get("main_menu_driver", db_user.language),
            reply_markup=driver_main_menu(db_user.language, False)
        )
    else:
        await message.answer(
            texts.get("main_menu_passenger", db_user.language),
            reply_markup=passenger_main_menu(db_user.language)
        )

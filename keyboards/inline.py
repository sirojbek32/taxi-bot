from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from utils.texts import texts
from keyboards.callback_data import LanguageCallback, RoleCallback, OrderActionCallback, RatingCallback

def language_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton(text="O'zbekcha 🇺🇿", callback_data=LanguageCallback(code="uz").pack()),
            InlineKeyboardButton(text="Русский 🇷🇺", callback_data=LanguageCallback(code="ru").pack()),
            InlineKeyboardButton(text="English 🇬🇧", callback_data=LanguageCallback(code="en").pack())
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def role_keyboard(lang: str) -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton(text=texts.get("role_passenger", lang), callback_data=RoleCallback(role="passenger").pack()),
            InlineKeyboardButton(text=texts.get("role_driver", lang), callback_data=RoleCallback(role="driver").pack())
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def order_confirm_keyboard(lang: str, order_id: int) -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton(text=texts.get("btn_confirm", lang), callback_data=OrderActionCallback(action="confirm", order_id=order_id).pack()),
            InlineKeyboardButton(text=texts.get("btn_cancel", lang), callback_data=OrderActionCallback(action="cancel", order_id=order_id).pack())
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def driver_match_keyboard(lang: str, order_id: int) -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton(text=texts.get("btn_accept", lang), callback_data=OrderActionCallback(action="accept", order_id=order_id).pack()),
            InlineKeyboardButton(text=texts.get("btn_decline", lang), callback_data=OrderActionCallback(action="decline", order_id=order_id).pack())
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def rating_keyboard(lang: str, order_id: int, target_role: str) -> InlineKeyboardMarkup:
    keyboard = []
    # Create a 1-5 rating buttons row
    buttons = [
        InlineKeyboardButton(
            text=f"{i} ⭐", 
            callback_data=RatingCallback(score=i, order_id=order_id, target_role=target_role).pack()
        ) for i in range(1, 6)
    ]
    keyboard.append(buttons)
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from utils.texts import texts

def phone_share_keyboard(lang: str) -> ReplyKeyboardMarkup:
    btn = KeyboardButton(text=texts.get("share_phone_btn", lang), request_contact=True)
    return ReplyKeyboardMarkup(keyboard=[[btn]], resize_keyboard=True, one_time_keyboard=True)

def passenger_main_menu(lang: str) -> ReplyKeyboardMarkup:
    btn_order = KeyboardButton(text=texts.get("btn_order", lang))
    btn_history = KeyboardButton(text=texts.get("btn_history", lang))
    btn_driver_reg = KeyboardButton(text=texts.get("btn_driver_reg", lang))
    
    keyboard = [
        [btn_order],
        [btn_history, btn_driver_reg]
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def driver_main_menu(lang: str, is_online: bool) -> ReplyKeyboardMarkup:
    status_text = texts.get("btn_driver_status", lang)
    btn_status = KeyboardButton(text=status_text)
    btn_stats = KeyboardButton(text=texts.get("btn_stats", lang))
    btn_history = KeyboardButton(text=texts.get("btn_history", lang))
    
    keyboard = [
        [btn_status],
        [btn_stats, btn_history]
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

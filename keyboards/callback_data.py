from aiogram.filters.callback_data import CallbackData

class LanguageCallback(CallbackData, prefix="lang"):
    code: str

class RoleCallback(CallbackData, prefix="role"):
    role: str

class OrderActionCallback(CallbackData, prefix="order"):
    action: str  # confirm, cancel, accept, decline, complete
    order_id: int

class RatingCallback(CallbackData, prefix="rate"):
    score: int
    order_id: int
    target_role: str  # driver, passenger

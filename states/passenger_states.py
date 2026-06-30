from aiogram.fsm.state import State, StatesGroup

class PassengerRegistration(StatesGroup):
    waiting_for_phone = State()
    waiting_for_name = State()

class PassengerOrder(StatesGroup):
    waiting_from_address = State()
    waiting_to_address = State()
    confirming_order = State()
    rating_driver = State()

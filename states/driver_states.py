from aiogram.fsm.state import State, StatesGroup

class DriverRegistration(StatesGroup):
    waiting_for_car_model = State()
    waiting_for_car_number = State()
    waiting_for_car_color = State()
    waiting_for_license_photo = State()

class DriverState(StatesGroup):
    rating_passenger = State()

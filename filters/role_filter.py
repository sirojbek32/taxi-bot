from aiogram.filters import Filter
from aiogram.types import Message, CallbackQuery
from database.models import User

class RoleFilter(Filter):
    def __init__(self, allowed_roles: list[str]) -> None:
        self.allowed_roles = allowed_roles

    async def __call__(self, event: Message | CallbackQuery, db_user: User) -> bool:
        return db_user.role in self.allowed_roles

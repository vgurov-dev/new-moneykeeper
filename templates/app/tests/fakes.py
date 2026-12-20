import uuid

from app.modules.users.models import User


class FakeUserRepo:
    def __init__(self) -> None:
        self.items: dict[str, User] = {}

    async def get_by_email(self, email: str) -> User | None:
        return self.items.get(email)

    async def add(self, user: User) -> User:
        self.items[user.email] = user
        return user

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return next((u for u in self.items.values() if u.id == user_id), None)

    async def save(self, user: User) -> User:
        self.items[user.email] = user
        return user

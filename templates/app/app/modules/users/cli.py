# app/modules/users/cli.py
import asyncio
import getpass
import sys

from app.core.db import SessionLocal
from app.modules.users.deps import get_secret_box
from app.modules.users.repo import UserRepo
from app.modules.users.service import UserService


async def _create(email: str, password: str) -> None:
    async with SessionLocal() as s, s.begin():
        await UserService(UserRepo(s), get_secret_box()).create(email, password)


def main() -> None:
    email = input("email: ")
    password = getpass.getpass("password: ")
    if password != getpass.getpass("repeat: "):
        sys.exit("passwords differ")
    asyncio.run(_create(email, password))


if __name__ == "__main__":
    main()

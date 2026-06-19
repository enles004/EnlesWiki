import asyncio

from sqlalchemy import select

from src.dependencies import get_session_factory, get_auth_service
from src.domain import User


async def create_account():
    email = "admin@enleswiki.com"
    username = "Faris - Admin"
    auth_service = get_auth_service()
    session_factory = get_session_factory()
    hashed_password = await auth_service.hash_password("Fuoc123!")
    user = User(
        email=email,
        username=username,
        hashed_password=hashed_password,
    )
    async with session_factory() as session:
        exists = await session.execute(select(User).where(User.email == email))
        if exists.scalar():
            print(f"User with email {email} already exists.")
            return
        session.add(user)
        await session.commit()
    print(f"User with email {email} created successfully.")


if __name__ == "__main__":
    asyncio.run(create_account())

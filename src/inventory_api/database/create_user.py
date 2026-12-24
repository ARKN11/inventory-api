import asyncio
from getpass import getpass

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import select

from inventory_api.database.connection import SessionFactory, engine
from inventory_api.models import Role, User
from inventory_api.schemas.user import UserEmail, UserPassword
from inventory_api.services.password_service import hash_password

email_adapter = TypeAdapter(UserEmail)
password_adapter = TypeAdapter(UserPassword)


def get_user_credentials() -> tuple[str, str, str] | None:
    email_input = input("User email: ").strip()

    try:
        email = str(email_adapter.validate_python(email_input))
    except ValidationError:
        print("Invalid email address.")
        return None

    password_input = getpass("User password: ")

    try:
        password = password_adapter.validate_python(password_input)
    except ValidationError:
        print("Password must contain between 8 and 128 characters.")
        return None

    password_confirmation = getpass("Confirm password: ")

    if password.get_secret_value() != password_confirmation:
        print("Passwords do not match.")
        return None

    role_name = input("Role name: ").strip()

    if not role_name:
        print("Role name cannot be empty.")
        return None

    return email, password.get_secret_value(), role_name


async def create_user(
    email: str,
    password: str,
    role_name: str,
) -> None:
    async with SessionFactory.begin() as session:
        existing_user = await session.scalar(select(User).where(User.email == email))

        if existing_user is not None:
            raise ValueError("A user with this email already exists.")

        role = await session.scalar(select(Role).where(Role.name == role_name))

        if role is None:
            raise ValueError(f"Role '{role_name}' not found.")

        user = User(
            email=email,
            password_hash=hash_password(password),
            role_id=role.id,
        )

        session.add(user)


async def main() -> None:
    try:
        credentials = get_user_credentials()

        if credentials is None:
            return

        email, password, role_name = credentials

        await create_user(email, password, role_name)

        print(f"User created successfully: {email} ({role_name})")

    except ValueError as error:
        print(f"Could not create user: {error}")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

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


def get_admin_credentials() -> tuple[str, str] | None:
    email_input = input("Admin email: ").strip()

    try:
        email = str(email_adapter.validate_python(email_input))
    except ValidationError:
        print("Invalid email address.")
        return None

    password_input = getpass("Admin password: ")

    try:
        password = password_adapter.validate_python(password_input)
    except ValidationError:
        print("Password must contain between 8 and 128 characters.")
        return None

    password_confirmation = getpass("Confirm password: ")

    if password.get_secret_value() != password_confirmation:
        print("Passwords do not match.")
        return None

    return email, password.get_secret_value()


async def create_admin(email: str, password: str) -> None:
    async with SessionFactory.begin() as session:
        existing_user = await session.scalar(select(User).where(User.email == email))

        if existing_user is not None:
            raise ValueError("A user with this email already exists.")

        admin_role = await session.scalar(select(Role).where(Role.name == "admin"))

        if admin_role is None:
            raise ValueError("Admin role not found. Run the RBAC seed first.")

        admin = User(
            email=email,
            password_hash=hash_password(password),
            role_id=admin_role.id,
        )

        session.add(admin)


async def main() -> None:
    try:
        credentials = get_admin_credentials()

        if credentials is None:
            return

        email, password = credentials
        await create_admin(email, password)

        print(f"Admin account created successfully: {email}")

    except ValueError as exc:
        print(f"Could not create admin: {exc}")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

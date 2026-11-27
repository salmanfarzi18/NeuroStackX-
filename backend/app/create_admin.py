"""Create the first workspace administrator from a trusted backend console."""

import argparse
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.models import User
from app.schemas.schemas import UserCreate


def create_first_admin(username: str, email: str, password: str) -> None:
    if not 12 <= len(password.encode("utf-8")) <= 72:
        raise ValueError("Use a password between 12 and 72 UTF-8 bytes.")
    try:
        details = UserCreate(username=username.strip(), email=email.strip(), password=password, role="admin")
    except ValidationError:
        raise ValueError("Enter a valid username, email, and password.") from None
    if not 1 <= len(details.username) <= 100 or len(details.email) > 100:
        raise ValueError("Enter a username and email of no more than 100 characters each.")
    with SessionLocal.begin() as db:
        if db.scalar(select(User.id).where(User.role == "admin").limit(1)) is not None:
            raise ValueError("An administrator already exists. Manage accounts in the workspace.")
        db.add(User(username=details.username, email=details.email, role=details.role,
                    hashed_password=get_password_hash(password)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    parser.add_argument("email")
    args = parser.parse_args()
    password = getpass("New administrator password: ")
    if password != getpass("Confirm administrator password: "):
        parser.error("Passwords did not match.")
    try:
        create_first_admin(args.username, args.email, password)
    except ValueError as error:
        parser.error(str(error))
    print("Workspace administrator created.")


if __name__ == "__main__":
    main()

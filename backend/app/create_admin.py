"""Create the first workspace administrator from a trusted backend console."""

import argparse
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.models import User
from app.schemas.schemas import UserCreate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    parser.add_argument("email")
    args = parser.parse_args()
    password = getpass("New administrator password: ")
    if password != getpass("Confirm administrator password: "):
        parser.error("Passwords did not match.")
    if not 12 <= len(password.encode("utf-8")) <= 72:
        parser.error("Use a password between 12 and 72 UTF-8 bytes.")
    try:
        details = UserCreate(username=args.username, email=args.email, password=password, role="admin")
    except ValidationError:
        parser.error("Enter a valid username, email, and password.")
    with SessionLocal.begin() as db:
        if db.scalar(select(User.id).where(User.role == "admin").limit(1)) is not None:
            parser.error("An administrator already exists. Manage accounts in the workspace.")
        db.add(User(username=details.username, email=details.email, role=details.role,
                    hashed_password=get_password_hash(password)))
    print("Workspace administrator created.")


if __name__ == "__main__":
    main()

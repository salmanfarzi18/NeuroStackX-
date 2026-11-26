from argparse import ArgumentParser

from sqlalchemy import inspect

from app.core.database import Base, engine
from app.models import eb_models  # Register Executive Brain models.
from app.models.models import BrowserSession, PasswordReset, PublicInquiry


def main():
    parser = ArgumentParser(description="Apply the current NeuroStack schema.")
    parser.add_argument("--empty-database", action="store_true", help="Create the baseline tables in a verified empty database.")
    options = parser.parse_args()
    with engine.begin() as connection:
        if options.empty_database:
            if inspect(connection).get_table_names():
                parser.error("The database is not empty. Restore or migrate using a reviewed schema plan.")
            Base.metadata.create_all(connection)
        else:
            if not inspect(connection).has_table("users"):
                parser.error("The users table is missing. Initialize an empty database first.")
            Base.metadata.create_all(connection, tables=[
                BrowserSession.__table__, PasswordReset.__table__, PublicInquiry.__table__,
            ])


if __name__ == "__main__":
    main()

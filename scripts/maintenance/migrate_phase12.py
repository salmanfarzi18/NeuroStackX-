import os
import sys

# Add the 'app' directory to the path so we can import modules from it
sys.path.append(os.path.join(os.path.dirname(__file__), "app"))

from app.core.database import engine
from app.models.models import Base

def migrate():
    print("Creating Phase 12 Vision Tables...")
    Base.metadata.create_all(bind=engine)
    print("Migration complete!")

if __name__ == "__main__":
    migrate()

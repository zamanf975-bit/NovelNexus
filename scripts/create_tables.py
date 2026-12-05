
from backend.core.database import Base, engine

# Import all models so SQLAlchemy registers their tables.
from database.models import User, UserProfile, Book


def create_tables():
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")


if __name__ == "__main__":
    create_tables()

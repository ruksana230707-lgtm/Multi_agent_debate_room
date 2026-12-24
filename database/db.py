
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Get the database folder location
BASE_DIR = Path(__file__).resolve().parent

# SQLite database file
DATABASE_PATH = BASE_DIR / "debate_room.db"

DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"

# Create database engine
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# Create database sessions
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base class for all database models
Base = declarative_base()


# Initialise database tables
def init_db():
    from database import models
    Base.metadata.create_all(bind=engine)


# Get and close database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

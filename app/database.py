# Import tools for reading environment variables
import os
from dotenv import load_dotenv

# Import SQLAlchemy database tools
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# Load database credentials from the .env file
load_dotenv()

# Build the database connection URL securely
DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME"),
)

# Create the database engine
engine = create_engine(DATABASE_URL)

# Create a factory for opening database sessions
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)

# Base class for all database models
class Base(DeclarativeBase):
    pass
def get_db():
    db=SessionLocal()

    try:
        yield db # make the session available to the endpoint

    finally:
        db.close() #close the session after the request
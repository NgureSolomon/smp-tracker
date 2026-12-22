from sqlalchemy import Column, Integer, Numeric, DateTime, func
# Import the Base class from our database configuration
from app.database import Base

# Define the database model for daily check-ins
class CheckIn(Base):

    # Connect this model to the existing PostgreSQL table
    __tablename__ = "checkins"

    # Unique ID for every check-in
    id = Column(Integer, primary_key=True, index=True)

    sleep_hours = Column(Numeric(4, 2), nullable=False)

    water_intake = Column(Integer, nullable=False)

    steps = Column(Integer, nullable=False)

     # Let PostgreSQL automatically record the check-in date and time
    recorded_at = Column(
    DateTime,
    nullable=False,
    server_default=func.now()

)
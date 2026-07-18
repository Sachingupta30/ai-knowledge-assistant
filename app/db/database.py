# app/db/database.py

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

# The "engine" manages the actual connection to PostgreSQL
engine = create_engine(settings.DATABASE_URL)

# A "session" is like a workspace where you make changes (add/update/delete), 
# then "commit" to actually save them — similar to Django's ORM, just more explicit
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base is a special class that ALL our models will inherit from
Base = declarative_base()

# A helper function to get a database session for each request
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
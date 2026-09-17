"""
Database setup.

SQLite is used deliberately: this is an evaluation prototype, not a
production system. The important design decisions (tenant isolation,
audit immutability, role checks) are independent of which database
engine sits underneath, and SQLite lets a reviewer run this with zero
setup (no external DB server, no credentials to configure).
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "sqlite:///./audit_system.db"

# check_same_thread=False is required for SQLite when used with
# FastAPI's threaded request handling.
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

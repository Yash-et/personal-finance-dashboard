from sqlalchemy import text
from src.core.config import APP_NAME, DEFAULT_CURRENCY
from src.database.connection import (
    Base,
    SessionLocal,
    engine,
    initialize_database,
)


def test_application_configuration():
    assert APP_NAME == "Personal Finance Dashboard"
    assert DEFAULT_CURRENCY == "INR"


def test_database_engine():
    assert engine.dialect.name == "sqlite"


def test_database_initialization():
    initialize_database()

    assert engine is not None
    assert Base.metadata is not None


def test_database_session():
    session = SessionLocal()

    try:
        result = session.execute(text("SELECT 1")).scalar()
        assert result == 1
    finally:
        session.close()

import pytest
from app.core.config import settings

# Override Database URL to use a shared in-memory SQLite database
# This allows background tasks executing via SessionLocal to share the same DB state as tests
settings.DATABASE_URL = "sqlite:///file:testdb?mode=memory&cache=shared"

from fastapi.testclient import TestClient
from app.main import app
from app.core.database import Base, engine, SessionLocal

@pytest.fixture(scope="function")
def db_session():
    """Create a clean database session for each test function."""
    # Re-create tables on the test database instance
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client(db_session):
    """Provide a test client using the shared test database."""
    with TestClient(app) as test_client:
        yield test_client

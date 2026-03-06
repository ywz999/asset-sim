import pytest
import os
import asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch

# Import app and modules to patch
import app as app_module
import auth
from database import FinanceDbConnector

# Define Test Database
TEST_DB_FILE = "test_finance.db"
TEST_DB_URL = f"sqlite+aiosqlite:///{TEST_DB_FILE}"

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Setup and teardown the test database file."""
    if os.path.exists(TEST_DB_FILE):
        os.remove(TEST_DB_FILE)
    
    # Initialize the synchronous database schema
    db = FinanceDbConnector(TEST_DB_FILE)
    db.close()
    
    yield
    
    if os.path.exists(TEST_DB_FILE):
        os.remove(TEST_DB_FILE)

@pytest.fixture(scope="session")
def test_engine(event_loop):
    """Create an async engine for the test database."""
    engine = create_async_engine(TEST_DB_URL)
    yield engine
    event_loop.run_until_complete(engine.dispose())

@pytest.fixture(scope="function")
def db_session(test_engine, event_loop):
    """Provide a transactional session for tests."""
    # Create tables for auth (User)
    async def init_db():
        async with test_engine.begin() as conn:
            await conn.run_sync(auth.Base.metadata.create_all)
    
    event_loop.run_until_complete(init_db())

    async_session_factory = sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    session = async_session_factory()
    yield session
    event_loop.run_until_complete(session.close())

@pytest.fixture(scope="function")
def client(test_engine, db_session):
    """
    Create a TestClient with overridden dependencies.
    We patch app.DB_FILE and auth.get_async_session.
    """
    
    # Override the async session dependency for FastAPI Users
    async def override_get_async_session():
        yield db_session

    app_module.app.dependency_overrides[auth.get_async_session] = override_get_async_session
    
    # Patch the DB_FILE used by synchronous FinanceDbConnector in endpoints
    with patch("app.DB_FILE", TEST_DB_FILE):
        # Patch the engine used in lifespan to prevent touching prod DB
        with patch("app.engine", test_engine): 
            with TestClient(app_module.app) as c:
                yield c
    
    app_module.app.dependency_overrides.clear()

@pytest.fixture(scope="function")
def auth_headers(client):
    """
    Register and login a test user, returning the Authorization header.
    """
    email = "test@example.com"
    password = "password123"
    
    # Register
    client.post("/auth/register", json={"email": email, "password": password})
    
    # Login
    response = client.post("/auth/jwt/login", data={"username": email, "password": password})
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
"""
Basic smoke tests for Chef Nirmala.
Run with:  pytest test/ -v
"""
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

# Use an in-memory SQLite DB for tests (no PostgreSQL needed)
TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="session")
async def test_app():
    """Override the DB URL and return a test client."""
    import os
    os.environ.setdefault("DATABASE_URL", TEST_DB_URL)
    os.environ.setdefault("SECRET_KEY", "test-secret-key")
    os.environ.setdefault("GOOGLE_API_KEY", "fake-key")
    os.environ.setdefault("TAVILY_API_KEY", "fake-key")

    from main import app
    from database import engine, Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


@pytest.mark.anyio
async def test_redirect_root(test_app):
    resp = await test_app.get("/", follow_redirects=False)
    assert resp.status_code in (302, 307)


@pytest.mark.anyio
async def test_login_page(test_app):
    resp = await test_app.get("/login")
    assert resp.status_code == 200
    assert b"Sign In" in resp.content


@pytest.mark.anyio
async def test_register_page(test_app):
    resp = await test_app.get("/register")
    assert resp.status_code == 200
    assert b"Create account" in resp.content


@pytest.mark.anyio
async def test_register_and_login(test_app):
    # Register
    resp = await test_app.post(
        "/register",
        data={"username": "testuser", "email": "test@example.com", "password": "pass123"},
        follow_redirects=False,
    )
    assert resp.status_code in (302, 307)

    # Login
    resp = await test_app.post(
        "/login",
        data={"username": "testuser", "password": "pass123"},
        follow_redirects=False,
    )
    assert resp.status_code in (302, 307)


@pytest.mark.anyio
async def test_wrong_password(test_app):
    resp = await test_app.post(
        "/login",
        data={"username": "testuser", "password": "wrongpass"},
    )
    assert resp.status_code == 401

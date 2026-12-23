"""Pytest configuration: runs the API in SQLite "API testing mode".

Environment variables are set before the application (and its cached Settings)
is imported, so no PostgreSQL / Redis / Razorpay account is required.
"""
import os
import pathlib
import sys

import pytest
import pytest_asyncio

BACKEND_DIR = pathlib.Path(__file__).resolve().parent.parent
TEST_DB_PATH = BACKEND_DIR / "test_api.db"

if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-key-that-is-at-least-32-chars-long"
os.environ["RAZORPAY_KEY_ID"] = "rzp_test_mock_xxx"
os.environ["RAZORPAY_KEY_SECRET"] = "test_key_secret"
os.environ["RAZORPAY_WEBHOOK_SECRET"] = "whsec_test_secret"
os.environ["ENVIRONMENT"] = "development"
os.environ["DEBUG"] = "false"
os.environ["DEV_MOCK_PAYMENTS"] = "true"
os.environ["BCRYPT_ROUNDS"] = "4"
os.environ["SMTP_PASSWORD"] = ""

sys.path.insert(0, str(BACKEND_DIR))

import httpx  # noqa: E402
from app.main import app  # noqa: E402
from app.core.database import init_db, engine  # noqa: E402


@pytest.fixture(scope="session")
def state():
    """Shared mutable state between ordered API tests."""
    return {}


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def client():
    await init_db()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client
    await engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()

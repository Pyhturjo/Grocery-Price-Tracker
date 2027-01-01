import os

from dotenv import load_dotenv

load_dotenv()
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://grocery:grocery@localhost:5432/grocery_test",
)
os.environ["SECRET_KEY"] = "only-for-tests-only-for-tests-only-for-tests"

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.database import engine
from app.main import app
from app.models import Base
from app.services.auth import login_limit

PASSWORD = "correct horse battery"


@pytest.fixture(scope="session", autouse=True)
def database():
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def empty_tables(database):
    tables = ", ".join(name for name in Base.metadata.tables if name != "places")
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture(autouse=True)
def no_failed_logins():
    login_limit.failed.clear()


@pytest.fixture
def client():
    return TestClient(app, base_url="http://testserver/api")


@pytest.fixture
def log_in():
    def _log_in(email: str) -> TestClient:
        client = TestClient(app, base_url="http://testserver/api")
        account = {"email": email, "password": PASSWORD}
        client.post("/signup", json=account).raise_for_status()
        token = client.post("/login", json=account).json()["access_token"]
        client.headers["Authorization"] = f"Bearer {token}"
        return client

    return _log_in


@pytest.fixture
def anna(log_in):
    return log_in("anna@example.com")


@pytest.fixture
def ben(log_in):
    return log_in("ben@example.com")


@pytest.fixture
def receipt():
    return {
        "shop": {
            "name": "Rewe",
            "street": "Hauptstr. 1",
            "postcode": "10827",
            "city": "Berlin",
        },
        "date": "2026-12-01",
        "total": "4.47",
        "items": [
            {
                "product": {
                    "name": "Vollmilch",
                    "brand": "Weihenstephan",
                    "size": "1",
                    "unit": "l",
                },
                "price": "1.49",
                "quantity": "3",
            }
        ],
    }

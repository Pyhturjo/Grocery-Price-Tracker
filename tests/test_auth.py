import datetime as dt

import jwt
from sqlalchemy import text

from app.config import settings
from app.database import engine

ACCOUNT = {"email": "anna@example.com", "password": "correct horse battery"}


def test_signup_and_login(client):
    assert client.post("/signup", json=ACCOUNT).json() == {
        "id": 1,
        "email": "anna@example.com",
    }
    assert client.post("/login", json=ACCOUNT).json()["access_token"]


def test_password_is_stored_hashed(client):
    client.post("/signup", json=ACCOUNT)
    with engine.connect() as connection:
        stored = connection.scalar(text("SELECT password_hash FROM users"))
    assert stored.startswith("$argon2id$")


def test_email_can_be_used_once_whatever_the_case(client):
    client.post("/signup", json=ACCOUNT)
    again = client.post("/signup", json=ACCOUNT | {"email": "Anna@Example.com"})
    assert again.status_code == 409


def test_wrong_password_and_unknown_email_look_the_same(client):
    client.post("/signup", json=ACCOUNT)
    wrong = client.post("/login", json=ACCOUNT | {"password": "not the password"})
    unknown = client.post("/login", json=ACCOUNT | {"email": "ben@example.com"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_short_password_is_refused(client):
    response = client.post("/signup", json=ACCOUNT | {"password": "short"})
    assert response.status_code == 422


def test_receipts_need_a_login(client, receipt):
    assert client.get("/receipts").status_code == 401
    assert client.post("/receipts", json=receipt).status_code == 401


def test_expired_and_forged_tokens_are_refused(client):
    client.post("/signup", json=ACCOUNT)
    now = dt.datetime.now(dt.UTC)
    hour = dt.timedelta(hours=1)
    expired = jwt.encode({"sub": "1", "exp": now - hour}, settings.secret_key)
    forged = jwt.encode({"sub": "1", "exp": now + hour}, "x" * 40)
    for token in (expired, forged, "nonsense"):
        headers = {"Authorization": f"Bearer {token}"}
        assert client.get("/receipts", headers=headers).status_code == 401


def test_too_many_failed_logins(client):
    client.post("/signup", json=ACCOUNT)
    wrong = ACCOUNT | {"password": "not the password"}
    for _ in range(10):
        assert client.post("/login", json=wrong).status_code == 401
    assert client.post("/login", json=ACCOUNT).status_code == 429


def test_delete_account_with_its_receipts(anna, ben, receipt):
    anna.post("/receipts", json=receipt).raise_for_status()
    ben.post("/receipts", json=receipt).raise_for_status()

    refused = anna.post("/account/delete", json={"password": "not the password"})
    assert refused.status_code == 403
    assert anna.get("/account").json()["email"] == "anna@example.com"

    password = {"password": ACCOUNT["password"]}
    assert anna.post("/account/delete", json=password).status_code == 204
    assert anna.get("/account").status_code == 401
    assert anna.post("/login", json=ACCOUNT).status_code == 401
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM receipts")) == 1
    assert len(ben.get("/receipts").json()) == 1


def test_database_address_from_a_host_gets_the_driver():
    settings_with = type(settings)(
        database_url="postgresql://user:secret@host/db?sslmode=require",
        secret_key="x" * 32,
    )
    assert settings_with.database_url.startswith("postgresql+psycopg://user:")

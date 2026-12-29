"""Every test runs against an in-memory MongoDB, never a real server."""

from typing import Any

import mongomock
import pytest
from flask import Flask
from flask.testing import FlaskClient
from pymongo.database import Database
from werkzeug.security import generate_password_hash

from online_store import create_app
from online_store.settings import Settings
from online_store.users import service as users

PASSWORD = "Sifre-Deneme"
FAST_HASH = "pbkdf2:sha256:1"


@pytest.fixture(autouse=True)
def fast_password_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    """The real hash is slow on purpose, which would make every login in the tests slow."""
    monkeypatch.setattr(
        users,
        "generate_password_hash",
        lambda password: generate_password_hash(password, FAST_HASH),
    )


@pytest.fixture
def db() -> Database:
    return mongomock.MongoClient().online_store_test


@pytest.fixture
def app(db: Database) -> Flask:
    settings = Settings(secret_key="test-only-" * 4, cookie_secure=False)
    app = create_app(settings, db)
    app.config["TESTING"] = True
    return app


def create_user(db: Database, username: str) -> dict[str, Any]:
    return users.register(
        db,
        {
            "username": username,
            "password": PASSWORD,
            "email": f"{username}@example.com",
            "name": "Deneme",
            "surname": "Hesap",
        },
    )


def log_in(app: Flask, username: str) -> FlaskClient:
    client = app.test_client()
    response = client.post("/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200
    return client


@pytest.fixture
def visitor(app: Flask) -> FlaskClient:
    return app.test_client()


@pytest.fixture
def customer(app: Flask, db: Database) -> FlaskClient:
    create_user(db, "musteri")
    return log_in(app, "musteri")


@pytest.fixture
def other_customer(app: Flask, db: Database) -> FlaskClient:
    create_user(db, "digermusteri")
    return log_in(app, "digermusteri")


@pytest.fixture
def admin(app: Flask, db: Database) -> FlaskClient:
    create_user(db, "yonetici")
    users.promote(db, "yonetici")
    return log_in(app, "yonetici")


@pytest.fixture
def category_id(admin: FlaskClient) -> str:
    return admin.post("/categories", json={"name": "kitap"}).get_json()["id"]


@pytest.fixture
def product_id(admin: FlaskClient, category_id: str) -> str:
    body = {"name": "roman", "price": 19.99, "category_id": category_id, "amount_in_stock": 5}
    return admin.post("/products", json=body).get_json()["id"]

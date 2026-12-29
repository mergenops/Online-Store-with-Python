import pytest
from flask import Flask
from flask.testing import FlaskClient
from pymongo.database import Database

from tests.conftest import PASSWORD, create_user

NEW_USER = {
    "username": "yenimusteri",
    "password": PASSWORD,
    "email": "Yeni@Example.com",
    "name": "Yeni",
    "surname": "Hesap",
}


def test_register_creates_a_client_and_hides_the_password(
    visitor: FlaskClient, db: Database
) -> None:
    response = visitor.post("/register", json=NEW_USER)
    assert response.status_code == 201
    body = response.get_json()
    assert body["role"] == "client"
    assert body["is_active"] is True
    assert body["email"] == "yeni@example.com"
    assert "password" not in body
    assert db.users.find_one({"username": "yenimusteri"})["password"] != PASSWORD


@pytest.mark.parametrize("extra", [{"role": "admin"}, {"is_active": True}])
def test_register_rejects_fields_the_client_may_not_set(
    visitor: FlaskClient, extra: dict[str, object]
) -> None:
    response = visitor.post("/register", json={**NEW_USER, **extra})
    assert response.status_code == 422
    assert response.get_json()["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    ("password", "problem"),
    [
        ("Kisa-1", "8 to 128"),
        ("sifre-deneme", "uppercase"),
        ("SIFRE-DENEME", "lowercase"),
        ("SifreDeneme1", "special"),
    ],
)
def test_weak_passwords_are_rejected(visitor: FlaskClient, password: str, problem: str) -> None:
    response = visitor.post("/register", json={**NEW_USER, "password": password})
    assert response.status_code == 422
    assert problem in str(response.get_json()["errors"])


@pytest.mark.parametrize("same", ["username", "email"])
def test_username_and_email_are_unique(visitor: FlaskClient, same: str) -> None:
    visitor.post("/register", json=NEW_USER)
    second = {**NEW_USER, "username": "baskamusteri", "email": "baska@example.com"}
    second[same] = NEW_USER[same]
    response = visitor.post("/register", json=second)
    assert response.status_code == 409
    assert response.get_json()["code"] == "USER_EXISTS"


def test_login_fails_the_same_way_for_unknown_user_and_wrong_password(
    visitor: FlaskClient, db: Database
) -> None:
    create_user(db, "musteri")
    unknown = visitor.post("/login", json={"username": "olmayan", "password": PASSWORD})
    wrong = visitor.post("/login", json={"username": "musteri", "password": "Yanlis-Sifre"})
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.get_json() == wrong.get_json()


def test_logout_ends_the_session(customer: FlaskClient) -> None:
    assert customer.get("/cart").status_code == 200
    assert customer.post("/logout").status_code == 200
    assert customer.get("/cart").status_code == 401


def test_deactivated_user_loses_access_immediately(
    admin: FlaskClient, customer: FlaskClient, visitor: FlaskClient, db: Database
) -> None:
    user_id = db.users.find_one({"username": "musteri"})["_id"]
    response = admin.put(f"/users/{user_id}", json={"is_active": False})
    assert response.status_code == 200
    assert response.get_json()["is_active"] is False
    assert customer.get("/cart").status_code == 403
    login = visitor.post("/login", json={"username": "musteri", "password": PASSWORD})
    assert login.get_json()["code"] == "USER_INACTIVE"


def test_only_admins_change_users(customer: FlaskClient, db: Database) -> None:
    user_id = db.users.find_one({"username": "musteri"})["_id"]
    assert customer.put(f"/users/{user_id}", json={"is_active": True}).status_code == 403


def test_promote_admin_command(app: Flask, db: Database) -> None:
    create_user(db, "musteri")
    runner = app.test_cli_runner()
    assert runner.invoke(args=["promote-admin", "musteri"]).exit_code == 0
    assert db.users.find_one({"username": "musteri"})["role"] == "admin"
    missing = runner.invoke(args=["promote-admin", "olmayan"])
    assert missing.exit_code == 1
    assert "User not found" in missing.output

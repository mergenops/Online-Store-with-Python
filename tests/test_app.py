"""Settings, error format and API documentation."""

from decimal import Decimal

import pytest
from bson import Decimal128
from flask import Flask
from flask.testing import FlaskClient
from pymongo.errors import ServerSelectionTimeoutError

from online_store.money import to_money
from online_store.settings import SettingsError, load_settings


def test_settings_need_a_long_secret_key() -> None:
    for environ in ({}, {"SECRET_KEY": "kisa"}):
        with pytest.raises(SettingsError):
            load_settings(environ)


def test_settings_defaults_and_overrides() -> None:
    settings = load_settings({"SECRET_KEY": "x" * 32})
    assert settings.mongo_database == "online_store"
    assert settings.cookie_secure is True
    changed = {"SECRET_KEY": "x" * 32, "MONGO_DATABASE": "deneme", "COOKIE_SECURE": "false"}
    assert load_settings(changed).mongo_database == "deneme"
    assert load_settings(changed).cookie_secure is False


@pytest.mark.parametrize("stored", [10, 10.0, Decimal128("10.00")])
def test_old_and_new_price_formats_are_readable(stored: object) -> None:
    assert to_money(stored) == Decimal("10.00")


def test_unknown_routes_and_methods_use_the_same_error_format(visitor: FlaskClient) -> None:
    missing = visitor.get("/olmayan")
    assert missing.status_code == 404
    assert missing.get_json()["code"] == "NOT_FOUND"
    wrong_method = visitor.delete("/login")
    assert wrong_method.status_code == 405
    assert set(wrong_method.get_json()) == {"detail", "code"}


def test_broken_json_is_a_client_error(visitor: FlaskClient) -> None:
    response = visitor.post("/login", data="{bozuk", content_type="application/json")
    assert response.status_code == 400
    assert "code" in response.get_json()


def test_database_outage_gives_503_without_details(
    app: Flask, visitor: FlaskClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*args: object, **kwargs: object) -> None:
        raise ServerSelectionTimeoutError("mongodb://gizli-adres")

    monkeypatch.setattr("online_store.products.service.list_for_sale", fail)
    response = visitor.get("/products")
    assert response.status_code == 503
    assert response.get_json()["code"] == "DATABASE_UNAVAILABLE"
    assert "gizli-adres" not in response.get_data(as_text=True)


def test_every_endpoint_is_documented(visitor: FlaskClient) -> None:
    spec = visitor.get("/openapi.json").get_json()
    operations = [
        (path, method, operation)
        for path, methods in spec["paths"].items()
        for method, operation in methods.items()
        if method in {"get", "post", "put", "delete"}
    ]
    assert len(operations) == 19
    for path, method, operation in operations:
        assert operation.get("summary"), f"{method} {path}"
        assert operation.get("description"), f"{method} {path}"
    assert visitor.get("/docs").status_code == 200

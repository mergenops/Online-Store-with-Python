import pytest
from flask.testing import FlaskClient

UNKNOWN_ID = "0" * 24


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("get", "/cart", None),
        ("post", "/cart", {"product_id": UNKNOWN_ID, "count": 1}),
        ("delete", "/cart", None),
        ("put", f"/cart/items/{UNKNOWN_ID}", {"count": 1}),
        ("delete", f"/cart/items/{UNKNOWN_ID}", None),
    ],
)
def test_cart_needs_a_login(
    visitor: FlaskClient, method: str, path: str, body: dict[str, object] | None
) -> None:
    response = getattr(visitor, method)(path, json=body) if body else getattr(visitor, method)(path)
    assert response.status_code == 401
    assert response.get_json()["code"] == "LOGIN_REQUIRED"


def test_same_product_is_added_up(customer: FlaskClient, product_id: str) -> None:
    customer.post("/cart", json={"product_id": product_id, "count": 1})
    response = customer.post("/cart", json={"product_id": product_id, "count": 2})
    assert response.status_code == 201
    assert response.get_json() == {
        "items": [
            {
                "product_id": product_id,
                "name": "roman",
                "price": 19.99,
                "count": 3,
                "total_price": 59.97,
            }
        ],
        "total_price": 59.97,
    }


def test_cart_cannot_exceed_the_stock(customer: FlaskClient, product_id: str) -> None:
    too_many = customer.post("/cart", json={"product_id": product_id, "count": 6})
    assert too_many.status_code == 409
    assert too_many.get_json()["code"] == "OUT_OF_STOCK"

    customer.post("/cart", json={"product_id": product_id, "count": 4})
    assert customer.post("/cart", json={"product_id": product_id, "count": 2}).status_code == 409
    assert customer.put(f"/cart/items/{product_id}", json={"count": 6}).status_code == 409
    assert customer.get("/cart").get_json()["items"][0]["count"] == 4


def test_removing_a_product_updates_the_total(
    admin: FlaskClient, customer: FlaskClient, category_id: str, product_id: str
) -> None:
    body = {"name": "dergi", "price": 5, "category_id": category_id, "amount_in_stock": 9}
    magazine = admin.post("/products", json=body).get_json()["id"]
    customer.post("/cart", json={"product_id": product_id, "count": 1})
    customer.post("/cart", json={"product_id": magazine, "count": 2})
    assert customer.get("/cart").get_json()["total_price"] == 29.99

    response = customer.delete(f"/cart/items/{product_id}")
    assert response.get_json()["total_price"] == 10
    assert customer.delete(f"/cart/items/{product_id}").status_code == 404


def test_customers_only_reach_their_own_cart(
    customer: FlaskClient, other_customer: FlaskClient, product_id: str
) -> None:
    customer.post("/cart", json={"product_id": product_id, "count": 1})
    assert other_customer.get("/cart").get_json()["items"] == []
    assert other_customer.delete(f"/cart/items/{product_id}").status_code == 404
    assert other_customer.delete("/cart").status_code == 200
    assert len(customer.get("/cart").get_json()["items"]) == 1


def test_cart_follows_price_changes_and_deleted_products(
    admin: FlaskClient, customer: FlaskClient, category_id: str, product_id: str
) -> None:
    customer.post("/cart", json={"product_id": product_id, "count": 2})
    update = {
        "name": "roman",
        "price": 10.5,
        "category_id": category_id,
        "amount_in_stock": 5,
        "in_stock": True,
    }
    admin.put(f"/products/{product_id}", json=update)
    assert customer.get("/cart").get_json()["total_price"] == 21
    admin.delete(f"/products/{product_id}")
    assert customer.get("/cart").get_json() == {"items": [], "total_price": 0}


def test_clearing_twice_is_fine(customer: FlaskClient, product_id: str) -> None:
    customer.post("/cart", json={"product_id": product_id, "count": 1})
    assert customer.delete("/cart").status_code == 200
    assert customer.delete("/cart").status_code == 200
    assert customer.get("/cart").get_json()["items"] == []


@pytest.mark.parametrize("count", [0, -1, "cok"])
def test_invalid_counts_are_rejected(customer: FlaskClient, product_id: str, count: object) -> None:
    response = customer.post("/cart", json={"product_id": product_id, "count": count})
    assert response.status_code == 422


def test_unknown_product_is_not_added(customer: FlaskClient) -> None:
    response = customer.post("/cart", json={"product_id": UNKNOWN_ID, "count": 1})
    assert response.status_code == 404

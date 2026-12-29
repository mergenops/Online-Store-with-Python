"""Categories and products."""

import pytest
from flask.testing import FlaskClient

UNKNOWN_ID = "0" * 24


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "/categories"),
        ("put", f"/categories/{UNKNOWN_ID}"),
        ("delete", f"/categories/{UNKNOWN_ID}"),
        ("post", "/products"),
        ("put", f"/products/{UNKNOWN_ID}"),
        ("delete", f"/products/{UNKNOWN_ID}"),
    ],
)
def test_changes_need_an_admin(
    visitor: FlaskClient, customer: FlaskClient, method: str, path: str
) -> None:
    body = {
        "name": "deneme",
        "price": 1,
        "category_id": UNKNOWN_ID,
        "amount_in_stock": 1,
    }
    if path.startswith("/categories"):
        body = {"name": "deneme"}
    elif method == "put":
        body["in_stock"] = True
    payload = {} if method == "delete" else {"json": body}
    assert getattr(visitor, method)(path, **payload).status_code == 401
    assert getattr(customer, method)(path, **payload).status_code == 403


def test_category_lifecycle(admin: FlaskClient, visitor: FlaskClient, category_id: str) -> None:
    assert admin.post("/categories", json={"name": "kitap"}).status_code == 409
    renamed = admin.put(f"/categories/{category_id}", json={"name": "kitaplar"})
    assert renamed.get_json() == {"id": category_id, "name": "kitaplar"}
    assert visitor.get(f"/categories/{category_id}").get_json()["name"] == "kitaplar"
    assert visitor.get("/categories").get_json()["total"] == 1
    assert admin.delete(f"/categories/{category_id}").status_code == 200
    assert visitor.get(f"/categories/{category_id}").status_code == 404


def test_category_with_products_is_not_deleted(
    admin: FlaskClient, category_id: str, product_id: str
) -> None:
    response = admin.delete(f"/categories/{category_id}")
    assert response.status_code == 409
    assert response.get_json()["code"] == "CATEGORY_IN_USE"


def test_product_keeps_its_cents_and_shows_its_category(
    visitor: FlaskClient, category_id: str, product_id: str
) -> None:
    product = visitor.get("/products").get_json()["products"][0]
    assert product == {
        "id": product_id,
        "name": "roman",
        "price": 19.99,
        "amount_in_stock": 5,
        "in_stock": True,
        "category_id": category_id,
        "category": "kitap",
    }


def test_adding_an_existing_product_only_raises_the_stock(
    admin: FlaskClient, category_id: str, product_id: str
) -> None:
    body = {"name": "roman", "price": 1, "category_id": category_id, "amount_in_stock": 3}
    response = admin.post("/products", json=body)
    assert response.status_code == 200
    assert response.get_json()["id"] == product_id
    assert response.get_json()["amount_in_stock"] == 8
    assert response.get_json()["price"] == 19.99


@pytest.mark.parametrize(
    "change",
    [
        {"price": 0},
        {"price": -5},
        {"price": "NaN"},
        {"amount_in_stock": 0},
        {"amount_in_stock": 1.5},
        {"category_id": "gecersiz"},
        {"name": ""},
    ],
)
def test_invalid_products_are_rejected(
    admin: FlaskClient, category_id: str, change: dict[str, object]
) -> None:
    body = {"name": "roman", "price": 10, "category_id": category_id, "amount_in_stock": 1}
    assert admin.post("/products", json={**body, **change}).status_code == 422


def test_product_needs_an_existing_category(admin: FlaskClient) -> None:
    body = {"name": "roman", "price": 10, "category_id": UNKNOWN_ID, "amount_in_stock": 1}
    assert admin.post("/products", json=body).get_json()["code"] == "CATEGORY_NOT_FOUND"


def test_sold_out_and_hidden_products_are_not_listed(
    admin: FlaskClient, visitor: FlaskClient, category_id: str, product_id: str
) -> None:
    body = {"name": "roman", "price": 10, "category_id": category_id}
    for state in (
        {"amount_in_stock": 0, "in_stock": True},
        {"amount_in_stock": 4, "in_stock": False},
    ):
        assert admin.put(f"/products/{product_id}", json={**body, **state}).status_code == 200
        assert visitor.get("/products").get_json() == {"products": [], "total": 0}


def test_product_names_stay_unique_on_update(
    admin: FlaskClient, category_id: str, product_id: str
) -> None:
    body = {"name": "dergi", "price": 5, "category_id": category_id, "amount_in_stock": 1}
    other = admin.post("/products", json=body).get_json()["id"]
    update = {**body, "name": "roman", "in_stock": True}
    assert admin.put(f"/products/{other}", json=update).status_code == 409


def test_products_are_paged_and_filtered_by_category(
    admin: FlaskClient, visitor: FlaskClient, category_id: str
) -> None:
    second = admin.post("/categories", json={"name": "oyuncak"}).get_json()["id"]
    for index in range(5):
        body = {"name": f"kitap {index}", "price": 5, "category_id": category_id}
        admin.post("/products", json={**body, "amount_in_stock": 1})
    page = visitor.get("/products?page=2&page_size=2").get_json()
    assert [product["name"] for product in page["products"]] == ["kitap 2", "kitap 3"]
    assert page["total"] == 5
    assert visitor.get(f"/products/category/{category_id}").get_json()["total"] == 5
    assert visitor.get(f"/products/category/{second}").get_json()["total"] == 0
    assert visitor.get(f"/products/category/{UNKNOWN_ID}").status_code == 404
    for query in ("page_size=1000", "page=0", f"page={10**20}"):
        assert visitor.get(f"/products?{query}").status_code == 422


def test_unknown_products_give_404(admin: FlaskClient) -> None:
    assert admin.delete(f"/products/{UNKNOWN_ID}").status_code == 404
    assert admin.delete("/products/gecersiz").status_code == 404

from typing import Any

from bson import ObjectId
from pymongo import ASCENDING, ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from online_store.categories.service import get_category, get_category_names
from online_store.errors import Conflict, NotFound
from online_store.money import to_money, to_stored

FOR_SALE = {"in_stock": True, "amount_in_stock": {"$gt": 0}}


def list_for_sale(
    db: Database, page: int, page_size: int, category_id: ObjectId | None = None
) -> dict[str, Any]:
    query = dict(FOR_SALE)
    if category_id is not None:
        query["category_id"] = get_category(db, category_id)["_id"]
    cursor = db.products.find(query).sort("name", ASCENDING)
    products = list(cursor.skip((page - 1) * page_size).limit(page_size))
    names = get_category_names(db, (product["category_id"] for product in products))
    return {
        "products": [_view(product, names.get(product["category_id"])) for product in products],
        "total": db.products.count_documents(query),
    }


def add_product(db: Database, data: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """Create a product, or add to the stock when the name exists. Returns (product, created)."""
    category = get_category(db, data["category_id"])
    product = {
        "name": data["name"],
        "amount_in_stock": data["amount_in_stock"],
        "in_stock": True,
        "price": to_stored(data["price"]),
        "category_id": category["_id"],
    }
    try:
        db.products.insert_one(product)
        return _view(product, category["name"]), True
    except DuplicateKeyError:
        existing = db.products.find_one_and_update(
            {"name": data["name"]},
            {"$inc": {"amount_in_stock": data["amount_in_stock"]}},
            return_document=ReturnDocument.AFTER,
        )
    if existing is None:
        raise _not_found()
    names = get_category_names(db, [existing["category_id"]])
    return _view(existing, names.get(existing["category_id"])), False


def update_product(db: Database, product_id: ObjectId, data: dict[str, Any]) -> dict[str, Any]:
    category = get_category(db, data["category_id"])
    values = {**data, "price": to_stored(data["price"])}
    try:
        product = db.products.find_one_and_update(
            {"_id": product_id}, {"$set": values}, return_document=ReturnDocument.AFTER
        )
    except DuplicateKeyError as error:
        raise Conflict("PRODUCT_EXISTS", "Another product has this name.") from error
    if product is None:
        raise _not_found()
    return _view(product, category["name"])


def delete_product(db: Database, product_id: ObjectId) -> None:
    if db.products.delete_one({"_id": product_id}).deleted_count == 0:
        raise _not_found()
    # Carts also skip unknown products, so a crash between the two writes does no harm.
    db.cart.update_many({}, {"$pull": {"items": {"product_id": product_id}}})


def _view(product: dict[str, Any], category_name: str | None) -> dict[str, Any]:
    return {
        "id": product["_id"],
        "name": product["name"],
        "price": to_money(product["price"]),
        "amount_in_stock": product["amount_in_stock"],
        "in_stock": product["in_stock"],
        "category_id": product["category_id"],
        "category": category_name,
    }


def _not_found() -> NotFound:
    return NotFound("PRODUCT_NOT_FOUND", "Product not found.")

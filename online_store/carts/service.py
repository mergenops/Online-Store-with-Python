"""One cart per user. Prices are read from the products, so a cart is never out of date."""

from decimal import Decimal
from typing import Any

from bson import ObjectId
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from online_store.errors import Conflict, NotFound
from online_store.money import to_money


def get_cart(db: Database, user_id: ObjectId) -> dict[str, Any]:
    cart = db.cart.find_one({"user_id": user_id}) or {"items": []}
    product_ids = [item["product_id"] for item in cart["items"]]
    products = {
        product["_id"]: product for product in db.products.find({"_id": {"$in": product_ids}})
    }
    items = [
        _view(products[item["product_id"]], item["count"])
        for item in cart["items"]
        if item["product_id"] in products
    ]
    return {
        "items": items,
        "total_price": sum((item["total_price"] for item in items), start=Decimal(0)),
    }


def add_item(db: Database, user_id: ObjectId, product_id: ObjectId, count: int) -> dict[str, Any]:
    """Add ``count`` pieces, on top of the pieces that are already in the cart."""
    stock = _get_stock(db, product_id)
    if not _increase(db, user_id, product_id, count, stock):
        if count > stock or _contains(db, user_id, product_id):
            raise _out_of_stock()
        try:
            db.cart.update_one(
                {"user_id": user_id, "items.product_id": {"$ne": product_id}},
                {"$push": {"items": {"product_id": product_id, "count": count}}},
                upsert=True,
            )
        except DuplicateKeyError:
            # A parallel request has just created the cart with the same product.
            if not _increase(db, user_id, product_id, count, stock):
                raise _out_of_stock() from None
    return get_cart(db, user_id)


def set_count(db: Database, user_id: ObjectId, product_id: ObjectId, count: int) -> dict[str, Any]:
    if count > _get_stock(db, product_id):
        raise _out_of_stock()
    result = db.cart.update_one(
        {"user_id": user_id, "items.product_id": product_id}, {"$set": {"items.$.count": count}}
    )
    if result.matched_count == 0:
        raise _item_not_found()
    return get_cart(db, user_id)


def remove_item(db: Database, user_id: ObjectId, product_id: ObjectId) -> dict[str, Any]:
    result = db.cart.update_one(
        {"user_id": user_id, "items.product_id": product_id},
        {"$pull": {"items": {"product_id": product_id}}},
    )
    if result.matched_count == 0:
        raise _item_not_found()
    return get_cart(db, user_id)


def clear_cart(db: Database, user_id: ObjectId) -> None:
    db.cart.delete_one({"user_id": user_id})


def _increase(
    db: Database, user_id: ObjectId, product_id: ObjectId, count: int, stock: int
) -> bool:
    """Atomically raise the count, only while the new total stays within the stock."""
    fits = {"product_id": product_id, "count": {"$lte": stock - count}}
    result = db.cart.update_one(
        {"user_id": user_id, "items": {"$elemMatch": fits}}, {"$inc": {"items.$.count": count}}
    )
    return result.matched_count == 1


def _contains(db: Database, user_id: ObjectId, product_id: ObjectId) -> bool:
    return db.cart.find_one({"user_id": user_id, "items.product_id": product_id}) is not None


def _get_stock(db: Database, product_id: ObjectId) -> int:
    product = db.products.find_one({"_id": product_id}, {"amount_in_stock": 1, "in_stock": 1})
    if product is None:
        raise NotFound("PRODUCT_NOT_FOUND", "Product not found.")
    return product["amount_in_stock"] if product["in_stock"] else 0


def _view(product: dict[str, Any], count: int) -> dict[str, Any]:
    price = to_money(product["price"])
    return {
        "product_id": product["_id"],
        "name": product["name"],
        "price": price,
        "count": count,
        "total_price": price * count,
    }


def _out_of_stock() -> Conflict:
    return Conflict("OUT_OF_STOCK", "There are not enough pieces in stock.")


def _item_not_found() -> NotFound:
    return NotFound("CART_ITEM_NOT_FOUND", "This product is not in the cart.")

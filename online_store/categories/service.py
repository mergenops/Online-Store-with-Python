from collections.abc import Iterable
from typing import Any

from bson import ObjectId
from pymongo import ASCENDING, ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from online_store.errors import Conflict, NotFound


def list_categories(db: Database, page: int, page_size: int) -> dict[str, Any]:
    cursor = db.categories.find().sort("name", ASCENDING)
    return {
        "categories": list(cursor.skip((page - 1) * page_size).limit(page_size)),
        "total": db.categories.count_documents({}),
    }


def get_category(db: Database, category_id: ObjectId) -> dict[str, Any]:
    category = db.categories.find_one({"_id": category_id})
    if category is None:
        raise _not_found()
    return category


def get_category_names(db: Database, category_ids: Iterable[ObjectId]) -> dict[ObjectId, str]:
    """Names of many categories with one query."""
    cursor = db.categories.find({"_id": {"$in": list(set(category_ids))}})
    return {category["_id"]: category["name"] for category in cursor}


def create_category(db: Database, name: str) -> dict[str, Any]:
    category = {"name": name}
    try:
        db.categories.insert_one(category)
    except DuplicateKeyError as error:
        raise _name_taken() from error
    return category


def rename_category(db: Database, category_id: ObjectId, name: str) -> dict[str, Any]:
    try:
        category = db.categories.find_one_and_update(
            {"_id": category_id}, {"$set": {"name": name}}, return_document=ReturnDocument.AFTER
        )
    except DuplicateKeyError as error:
        raise _name_taken() from error
    if category is None:
        raise _not_found()
    return category


def delete_category(db: Database, category_id: ObjectId) -> None:
    if db.products.find_one({"category_id": category_id}, {"_id": 1}):
        raise Conflict("CATEGORY_IN_USE", "Move or delete the products of this category first.")
    if db.categories.delete_one({"_id": category_id}).deleted_count == 0:
        raise _not_found()


def _not_found() -> NotFound:
    return NotFound("CATEGORY_NOT_FOUND", "Category not found.")


def _name_taken() -> Conflict:
    return Conflict("CATEGORY_EXISTS", "Category already exists.")

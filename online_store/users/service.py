"""Accounts: registration, login checks and activation."""

from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash, generate_password_hash

from online_store.errors import Conflict, NotAllowed, NotAuthenticated, NotFound
from online_store.security import ROLE_ADMIN, ROLE_CLIENT


def register(db: Database, data: dict[str, Any]) -> dict[str, Any]:
    """Create an active client account. Role and status are never taken from the request."""
    user = {
        "username": data["username"],
        "password": generate_password_hash(data["password"]),
        "email": data["email"].lower(),
        "name": data["name"],
        "surname": data["surname"],
        "role": ROLE_CLIENT,
        "is_active": True,
    }
    try:
        db.users.insert_one(user)
    except DuplicateKeyError as error:
        raise Conflict("USER_EXISTS", "The username or email is already in use.") from error
    return user


def authenticate(db: Database, username: str, password: str) -> dict[str, Any]:
    user = db.users.find_one({"username": username})
    if user is None or not check_password_hash(user["password"], password):
        raise NotAuthenticated("INVALID_CREDENTIALS", "Invalid username or password.")
    if not user["is_active"]:
        raise NotAllowed("USER_INACTIVE", "This user is deactivated.")
    return user


def set_active(db: Database, user_id: ObjectId, is_active: bool) -> dict[str, Any]:
    return _update(db, {"_id": user_id}, {"is_active": is_active})


def promote(db: Database, username: str) -> dict[str, Any]:
    return _update(db, {"username": username}, {"role": ROLE_ADMIN})


def _update(db: Database, query: dict[str, Any], values: dict[str, Any]) -> dict[str, Any]:
    user = db.users.find_one_and_update(
        query, {"$set": values}, return_document=ReturnDocument.AFTER
    )
    if user is None:
        raise NotFound("USER_NOT_FOUND", "User not found.")
    return user

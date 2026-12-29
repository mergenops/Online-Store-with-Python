"""MongoDB connection and indexes."""

from flask import Flask, current_app
from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

from online_store.settings import Settings

EXTENSION_KEY = "online_store_db"
TIMEOUT_MS = 5000


def connect(settings: Settings) -> Database:
    # timeoutMS limits every operation, so a stopped database cannot block a request forever.
    client = MongoClient(
        settings.mongo_uri, serverSelectionTimeoutMS=TIMEOUT_MS, timeoutMS=TIMEOUT_MS
    )
    return client[settings.mongo_database]


def init_database(app: Flask, db: Database) -> None:
    """Create the indexes and make the database available to the requests of this app."""
    db.users.create_index([("username", ASCENDING)], unique=True)
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.categories.create_index([("name", ASCENDING)], unique=True)
    db.products.create_index([("name", ASCENDING)], unique=True)
    db.products.create_index([("category_id", ASCENDING)])
    db.cart.create_index([("user_id", ASCENDING)], unique=True)
    app.extensions[EXTENSION_KEY] = db


def get_db() -> Database:
    return current_app.extensions[EXTENSION_KEY]

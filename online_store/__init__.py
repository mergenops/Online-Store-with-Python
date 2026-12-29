"""Online store REST API built with Flask and MongoDB."""

from flask import Flask
from pymongo.database import Database

from online_store.carts.routes import blp as carts_blueprint
from online_store.categories.routes import blp as categories_blueprint
from online_store.database import connect, init_database
from online_store.errors import StoreApi, register_error_handlers
from online_store.http_types import ObjectIdConverter, object_id_to_openapi
from online_store.products.routes import blp as products_blueprint
from online_store.settings import Settings
from online_store.users.cli import promote_admin
from online_store.users.routes import blp as users_blueprint

SWAGGER_UI_URL = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/"


def create_app(settings: Settings, db: Database | None = None) -> Flask:
    """Build the application. Tests pass an in-memory ``db``."""
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=settings.secret_key,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=settings.cookie_secure,
        API_TITLE="Online Store API",
        API_VERSION="v2",
        OPENAPI_VERSION="3.0.3",
        OPENAPI_URL_PREFIX="/",
        OPENAPI_SWAGGER_UI_PATH="/docs",
        OPENAPI_SWAGGER_UI_URL=SWAGGER_UI_URL,
    )
    app.url_map.converters["oid"] = ObjectIdConverter
    init_database(app, connect(settings) if db is None else db)
    register_error_handlers(app)

    api = StoreApi(app)
    api.register_converter(ObjectIdConverter, object_id_to_openapi)
    for blueprint in (
        users_blueprint,
        categories_blueprint,
        products_blueprint,
        carts_blueprint,
    ):
        api.register_blueprint(blueprint)
    app.cli.add_command(promote_admin)
    return app

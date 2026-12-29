"""Errors raised by the services and the single JSON shape used for all of them."""

import logging
from http import HTTPStatus

import marshmallow as ma
from flask import Flask, Response, jsonify
from flask_smorest import Api
from pymongo.errors import PyMongoError
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)


class StoreError(Exception):
    """Base class of the expected errors. Subclasses set the HTTP status."""

    status = HTTPStatus.BAD_REQUEST

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail


class NotAuthenticated(StoreError):
    status = HTTPStatus.UNAUTHORIZED


class NotAllowed(StoreError):
    status = HTTPStatus.FORBIDDEN


class NotFound(StoreError):
    status = HTTPStatus.NOT_FOUND


class Conflict(StoreError):
    status = HTTPStatus.CONFLICT


class ErrorSchema(ma.Schema):
    detail = ma.fields.String(metadata={"description": "Okunabilir hata mesajı"})
    code = ma.fields.String(metadata={"description": "Makinece okunabilir hata kodu"})
    errors = ma.fields.Dict(metadata={"description": "Doğrulama hatalarında alan bazında mesajlar"})


class StoreApi(Api):
    """flask-smorest API that answers with ErrorSchema instead of its own error format."""

    ERROR_SCHEMA = ErrorSchema

    def handle_http_exception(self, error: HTTPException) -> tuple[Response, int, dict]:
        status = HTTPStatus(error.code or HTTPStatus.INTERNAL_SERVER_ERROR)
        body = {"detail": error.description or status.phrase, "code": status.name}
        headers = {}
        data = getattr(error, "data", None) or {}
        if "messages" in data:
            body = {
                "detail": "The request is not valid.",
                "code": "VALIDATION_ERROR",
                "errors": data["messages"],
            }
            headers = data.get("headers") or {}
        return jsonify(body), status, headers


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(StoreError)
    def handle_store_error(error: StoreError) -> tuple[Response, int]:
        return jsonify(detail=error.detail, code=error.code), error.status

    @app.errorhandler(PyMongoError)
    def handle_database_error(error: PyMongoError) -> tuple[Response, int]:
        logger.error("Database error", exc_info=error)
        return (
            jsonify(detail="The database is not available.", code="DATABASE_UNAVAILABLE"),
            HTTPStatus.SERVICE_UNAVAILABLE,
        )

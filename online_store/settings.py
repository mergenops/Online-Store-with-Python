"""Application settings, read from environment variables once at startup."""

import os
from collections.abc import Mapping
from dataclasses import dataclass

DEFAULT_MONGO_URI = "mongodb://localhost:27017"
DEFAULT_MONGO_DATABASE = "online_store"
MIN_SECRET_KEY_LENGTH = 32


class SettingsError(RuntimeError):
    """A required setting is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    secret_key: str
    mongo_uri: str = DEFAULT_MONGO_URI
    mongo_database: str = DEFAULT_MONGO_DATABASE
    cookie_secure: bool = True


def load_settings(environ: Mapping[str, str] = os.environ) -> Settings:
    secret_key = environ.get("SECRET_KEY", "")
    if len(secret_key) < MIN_SECRET_KEY_LENGTH:
        raise SettingsError(
            f"SECRET_KEY must be set to at least {MIN_SECRET_KEY_LENGTH} characters, "
            "see .env.example"
        )
    return Settings(
        secret_key=secret_key,
        mongo_uri=environ.get("MONGO_URI", DEFAULT_MONGO_URI),
        mongo_database=environ.get("MONGO_DATABASE", DEFAULT_MONGO_DATABASE),
        cookie_secure=environ.get("COOKIE_SECURE", "true").strip().lower() != "false",
    )

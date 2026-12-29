"""Session handling and access checks."""

from collections.abc import Callable
from functools import wraps
from typing import Any

from bson import ObjectId
from flask import g, session

from online_store.database import get_db
from online_store.errors import NotAllowed, NotAuthenticated

SESSION_USER_ID = "user_id"
ROLE_ADMIN = "admin"
ROLE_CLIENT = "client"


def start_session(user_id: ObjectId) -> None:
    session.clear()
    session[SESSION_USER_ID] = str(user_id)


def end_session() -> None:
    session.clear()


def _load_user() -> dict[str, Any]:
    """Read the user on every request, so deactivation and role changes apply immediately."""
    user_id = session.get(SESSION_USER_ID)
    user = get_db().users.find_one({"_id": ObjectId(user_id)}) if user_id else None
    if user is None:
        raise NotAuthenticated("LOGIN_REQUIRED", "Please log in first.")
    if not user["is_active"]:
        raise NotAllowed("USER_INACTIVE", "This user is deactivated.")
    return user


def login_required(view: Callable) -> Callable:
    @wraps(view)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        g.user = _load_user()
        return view(*args, **kwargs)

    return wrapper


def admin_required(view: Callable) -> Callable:
    @wraps(view)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        g.user = _load_user()
        if g.user["role"] != ROLE_ADMIN:
            raise NotAllowed("ADMIN_REQUIRED", "Only admins can do this.")
        return view(*args, **kwargs)

    return wrapper

from http import HTTPStatus
from typing import Any

from bson import ObjectId
from flask_smorest import Blueprint

from online_store.database import get_db
from online_store.http_types import MessageSchema
from online_store.security import admin_required, end_session, start_session
from online_store.users import service
from online_store.users.schemas import LoginSchema, RegisterSchema, UserSchema, UserStatusSchema

blp = Blueprint("users", __name__, description="Kayıt, giriş ve kullanıcı yönetimi")


@blp.route("/register", methods=["POST"])
@blp.doc(
    summary="Yeni müşteri hesabı açar",
    description="Herkes çağırabilir. Rol her zaman client olur. Oluşan kullanıcıyı döner.",
)
@blp.arguments(RegisterSchema)
@blp.response(HTTPStatus.CREATED, UserSchema)
@blp.alt_response(HTTPStatus.CONFLICT, description="Kullanıcı adı veya e-posta kullanımda")
def register(data: dict[str, Any]) -> dict[str, Any]:
    return service.register(get_db(), data)


@blp.route("/login", methods=["POST"])
@blp.doc(
    summary="Giriş yapar ve oturum çerezi verir",
    description="Herkes çağırabilir. Sonraki isteklerde çerez gönderilir. Kullanıcıyı döner.",
)
@blp.arguments(LoginSchema)
@blp.response(HTTPStatus.OK, UserSchema)
@blp.alt_response(HTTPStatus.UNAUTHORIZED, description="Kullanıcı adı veya şifre yanlış")
@blp.alt_response(HTTPStatus.FORBIDDEN, description="Hesap devre dışı")
def login(data: dict[str, str]) -> dict[str, Any]:
    user = service.authenticate(get_db(), data["username"], data["password"])
    start_session(user["_id"])
    return user


@blp.route("/logout", methods=["POST"])
@blp.doc(summary="Oturumu kapatır", description="Herkes çağırabilir. Oturum çerezini siler.")
@blp.response(HTTPStatus.OK, MessageSchema)
def logout() -> dict[str, str]:
    end_session()
    return {"message": "Logout successful."}


@blp.route("/users/<oid:user_id>", methods=["PUT"])
@blp.doc(
    summary="Kullanıcıyı etkinleştirir veya devre dışı bırakır",
    description="Yalnız admin çağırabilir. Güncel kullanıcıyı döner.",
)
@blp.arguments(UserStatusSchema)
@blp.response(HTTPStatus.OK, UserSchema)
@blp.alt_response(HTTPStatus.UNAUTHORIZED, description="Giriş yapılmamış")
@blp.alt_response(HTTPStatus.FORBIDDEN, description="Admin yetkisi yok")
@blp.alt_response(HTTPStatus.NOT_FOUND, description="Kullanıcı bulunamadı")
@admin_required
def set_user_status(data: dict[str, bool], user_id: ObjectId) -> dict[str, Any]:
    return service.set_active(get_db(), user_id, data["is_active"])

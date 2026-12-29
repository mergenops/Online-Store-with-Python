from http import HTTPStatus
from typing import Any

from bson import ObjectId
from flask import g
from flask.views import MethodView
from flask_smorest import Blueprint

from online_store.carts import service
from online_store.carts.schemas import CartAddSchema, CartCountSchema, CartSchema
from online_store.database import get_db
from online_store.http_types import MessageSchema
from online_store.security import login_required

blp = Blueprint(
    "cart",
    __name__,
    url_prefix="/cart",
    description="Giriş yapan kullanıcının kendi sepeti. Başka kullanıcının sepetine erişilemez.",
)


@blp.route("")
class Cart(MethodView):
    @blp.doc(
        summary="Sepeti getirir",
        description="Giriş yapan kullanıcı çağırabilir. Ürünleri ve güncel toplamı döner.",
    )
    @blp.response(HTTPStatus.OK, CartSchema)
    @blp.alt_response(HTTPStatus.UNAUTHORIZED, description="Giriş yapılmamış")
    @login_required
    def get(self) -> dict[str, Any]:
        return service.get_cart(get_db(), g.user["_id"])

    @blp.doc(
        summary="Sepete ürün ekler",
        description=(
            "Giriş yapan kullanıcı çağırabilir. Ürün sepette varsa adedi artar. "
            "Güncel sepeti döner."
        ),
    )
    @blp.arguments(CartAddSchema)
    @blp.response(HTTPStatus.CREATED, CartSchema)
    @blp.alt_response(HTTPStatus.UNAUTHORIZED, description="Giriş yapılmamış")
    @blp.alt_response(HTTPStatus.NOT_FOUND, description="Ürün bulunamadı")
    @blp.alt_response(HTTPStatus.CONFLICT, description="Stok yetersiz")
    @login_required
    def post(self, data: dict[str, Any]) -> dict[str, Any]:
        return service.add_item(get_db(), g.user["_id"], data["product_id"], data["count"])

    @blp.doc(
        summary="Sepeti boşaltır",
        description="Giriş yapan kullanıcı çağırabilir. Sepet zaten boşsa da başarılı döner.",
    )
    @blp.response(HTTPStatus.OK, MessageSchema)
    @blp.alt_response(HTTPStatus.UNAUTHORIZED, description="Giriş yapılmamış")
    @login_required
    def delete(self) -> dict[str, str]:
        service.clear_cart(get_db(), g.user["_id"])
        return {"message": "Cart cleared."}


@blp.route("/items/<oid:product_id>")
class CartItem(MethodView):
    @blp.doc(
        summary="Sepetteki ürünün adedini değiştirir",
        description="Giriş yapan kullanıcı çağırabilir. Güncel sepeti döner.",
    )
    @blp.arguments(CartCountSchema)
    @blp.response(HTTPStatus.OK, CartSchema)
    @blp.alt_response(HTTPStatus.UNAUTHORIZED, description="Giriş yapılmamış")
    @blp.alt_response(HTTPStatus.NOT_FOUND, description="Ürün sepette yok")
    @blp.alt_response(HTTPStatus.CONFLICT, description="Stok yetersiz")
    @login_required
    def put(self, data: dict[str, int], product_id: ObjectId) -> dict[str, Any]:
        return service.set_count(get_db(), g.user["_id"], product_id, data["count"])

    @blp.doc(
        summary="Ürünü sepetten çıkarır",
        description="Giriş yapan kullanıcı çağırabilir. Güncel sepeti döner.",
    )
    @blp.response(HTTPStatus.OK, CartSchema)
    @blp.alt_response(HTTPStatus.UNAUTHORIZED, description="Giriş yapılmamış")
    @blp.alt_response(HTTPStatus.NOT_FOUND, description="Ürün sepette yok")
    @login_required
    def delete(self, product_id: ObjectId) -> dict[str, Any]:
        return service.remove_item(get_db(), g.user["_id"], product_id)

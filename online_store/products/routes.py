from http import HTTPStatus
from typing import Any

from bson import ObjectId
from flask.views import MethodView
from flask_smorest import Blueprint

from online_store.database import get_db
from online_store.http_types import MessageSchema, PageQuerySchema
from online_store.products import service
from online_store.products.schemas import (
    ProductCreateSchema,
    ProductListSchema,
    ProductSchema,
    ProductUpdateSchema,
)
from online_store.security import admin_required

blp = Blueprint("products", __name__, url_prefix="/products", description="Ürünler ve stok")


@blp.route("")
class ProductCollection(MethodView):
    @blp.doc(
        summary="Satıştaki ürünleri listeler",
        description="Herkes çağırabilir. Stoğu biten ürünler görünmez. Sayfalı döner.",
    )
    @blp.arguments(PageQuerySchema, location="query")
    @blp.response(HTTPStatus.OK, ProductListSchema)
    def get(self, query: dict[str, int]) -> dict[str, Any]:
        return service.list_for_sale(get_db(), **query)

    @blp.doc(
        summary="Ürün ekler veya var olan ürünün stoğunu artırır",
        description=(
            "Yalnız admin çağırabilir. Aynı adda ürün varsa yalnız stoğu artar, fiyatı "
            "değişmez ve 200 döner. Yeni ürün 201 döner."
        ),
    )
    @blp.arguments(ProductCreateSchema)
    @blp.response(HTTPStatus.CREATED, ProductSchema)
    @blp.alt_response(HTTPStatus.OK, schema=ProductSchema, description="Stok artırıldı")
    @blp.alt_response(HTTPStatus.FORBIDDEN, description="Admin yetkisi yok")
    @blp.alt_response(HTTPStatus.NOT_FOUND, description="Kategori bulunamadı")
    @admin_required
    def post(self, data: dict[str, Any]) -> tuple[dict[str, Any], int]:
        product, created = service.add_product(get_db(), data)
        return product, HTTPStatus.CREATED if created else HTTPStatus.OK


@blp.route("/<oid:product_id>")
class ProductItem(MethodView):
    @blp.doc(
        summary="Ürünün tüm bilgilerini günceller",
        description="Yalnız admin çağırabilir. Güncel ürünü döner.",
    )
    @blp.arguments(ProductUpdateSchema)
    @blp.response(HTTPStatus.OK, ProductSchema)
    @blp.alt_response(HTTPStatus.FORBIDDEN, description="Admin yetkisi yok")
    @blp.alt_response(HTTPStatus.NOT_FOUND, description="Ürün veya kategori bulunamadı")
    @blp.alt_response(HTTPStatus.CONFLICT, description="Bu adda başka ürün var")
    @admin_required
    def put(self, data: dict[str, Any], product_id: ObjectId) -> dict[str, Any]:
        return service.update_product(get_db(), product_id, data)

    @blp.doc(
        summary="Ürünü siler",
        description="Yalnız admin çağırabilir. Ürün sepetlerden de çıkar.",
    )
    @blp.response(HTTPStatus.OK, MessageSchema)
    @blp.alt_response(HTTPStatus.FORBIDDEN, description="Admin yetkisi yok")
    @blp.alt_response(HTTPStatus.NOT_FOUND, description="Ürün bulunamadı")
    @admin_required
    def delete(self, product_id: ObjectId) -> dict[str, str]:
        service.delete_product(get_db(), product_id)
        return {"message": "Product deleted."}


@blp.route("/category/<oid:category_id>", methods=["GET"])
@blp.doc(
    summary="Bir kategorideki satıştaki ürünleri listeler",
    description="Herkes çağırabilir. Sayfalı döner.",
)
@blp.arguments(PageQuerySchema, location="query")
@blp.response(HTTPStatus.OK, ProductListSchema)
@blp.alt_response(HTTPStatus.NOT_FOUND, description="Kategori bulunamadı")
def list_by_category(query: dict[str, int], category_id: ObjectId) -> dict[str, Any]:
    return service.list_for_sale(get_db(), category_id=category_id, **query)

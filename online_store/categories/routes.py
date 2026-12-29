from http import HTTPStatus
from typing import Any

from bson import ObjectId
from flask.views import MethodView
from flask_smorest import Blueprint

from online_store.categories import service
from online_store.categories.schemas import CategoryListSchema, CategorySchema
from online_store.database import get_db
from online_store.http_types import MessageSchema, PageQuerySchema
from online_store.security import admin_required

blp = Blueprint("categories", __name__, url_prefix="/categories", description="Ürün kategorileri")


@blp.route("")
class CategoryCollection(MethodView):
    @blp.doc(
        summary="Kategorileri listeler",
        description="Herkes çağırabilir. Ada göre sıralı ve sayfalı döner.",
    )
    @blp.arguments(PageQuerySchema, location="query")
    @blp.response(HTTPStatus.OK, CategoryListSchema)
    def get(self, query: dict[str, int]) -> dict[str, Any]:
        return service.list_categories(get_db(), **query)

    @blp.doc(
        summary="Kategori oluşturur",
        description="Yalnız admin çağırabilir. Oluşan kategoriyi döner.",
    )
    @blp.arguments(CategorySchema)
    @blp.response(HTTPStatus.CREATED, CategorySchema)
    @blp.alt_response(HTTPStatus.FORBIDDEN, description="Admin yetkisi yok")
    @blp.alt_response(HTTPStatus.CONFLICT, description="Bu adda kategori var")
    @admin_required
    def post(self, data: dict[str, str]) -> dict[str, Any]:
        return service.create_category(get_db(), data["name"])


@blp.route("/<oid:category_id>")
class CategoryItem(MethodView):
    @blp.doc(summary="Tek kategoriyi getirir", description="Herkes çağırabilir.")
    @blp.response(HTTPStatus.OK, CategorySchema)
    @blp.alt_response(HTTPStatus.NOT_FOUND, description="Kategori bulunamadı")
    def get(self, category_id: ObjectId) -> dict[str, Any]:
        return service.get_category(get_db(), category_id)

    @blp.doc(
        summary="Kategorinin adını değiştirir",
        description="Yalnız admin çağırabilir. Güncel kategoriyi döner.",
    )
    @blp.arguments(CategorySchema)
    @blp.response(HTTPStatus.OK, CategorySchema)
    @blp.alt_response(HTTPStatus.FORBIDDEN, description="Admin yetkisi yok")
    @blp.alt_response(HTTPStatus.NOT_FOUND, description="Kategori bulunamadı")
    @blp.alt_response(HTTPStatus.CONFLICT, description="Bu adda kategori var")
    @admin_required
    def put(self, data: dict[str, str], category_id: ObjectId) -> dict[str, Any]:
        return service.rename_category(get_db(), category_id, data["name"])

    @blp.doc(
        summary="Kategoriyi siler",
        description="Yalnız admin çağırabilir. İçinde ürün olan kategori silinmez.",
    )
    @blp.response(HTTPStatus.OK, MessageSchema)
    @blp.alt_response(HTTPStatus.FORBIDDEN, description="Admin yetkisi yok")
    @blp.alt_response(HTTPStatus.NOT_FOUND, description="Kategori bulunamadı")
    @blp.alt_response(HTTPStatus.CONFLICT, description="Kategoride ürün var")
    @admin_required
    def delete(self, category_id: ObjectId) -> dict[str, str]:
        service.delete_category(get_db(), category_id)
        return {"message": "Category deleted successfully."}

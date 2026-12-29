"""MongoDB ids in URLs and JSON, plus the schemas shared by the features."""

import marshmallow as ma
from bson import ObjectId
from bson.errors import InvalidId
from werkzeug.routing import BaseConverter

OBJECT_ID_PATTERN = "[0-9a-fA-F]{24}"
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100
MAX_PAGE = 100_000


class ObjectIdConverter(BaseConverter):
    """Turns ``<oid:...>`` in a route into an ObjectId. Anything else is a 404."""

    regex = OBJECT_ID_PATTERN

    def to_python(self, value: str) -> ObjectId:
        return ObjectId(value)

    def to_url(self, value: ObjectId) -> str:
        return str(value)


def object_id_to_openapi(converter: ObjectIdConverter) -> dict[str, str]:
    return {"type": "string", "pattern": f"^{OBJECT_ID_PATTERN}$"}


class ObjectIdField(ma.fields.String):
    default_error_messages = {"invalid_id": "Not a valid id."}

    def _serialize(self, value: ObjectId | None, attr: str | None, obj: object, **kwargs):
        return None if value is None else str(value)

    def _deserialize(self, value: object, attr: str | None, data: object, **kwargs) -> ObjectId:
        text = super()._deserialize(value, attr, data, **kwargs)
        try:
            return ObjectId(text)
        except InvalidId as error:
            raise self.make_error("invalid_id") from error


class MessageSchema(ma.Schema):
    message = ma.fields.String(required=True, metadata={"description": "Sonuç mesajı"})


class PageQuerySchema(ma.Schema):
    class Meta:
        unknown = ma.EXCLUDE

    page = ma.fields.Integer(
        load_default=1,
        validate=ma.validate.Range(min=1, max=MAX_PAGE),
        metadata={"description": "Sayfa numarası, 1'den başlar"},
    )
    page_size = ma.fields.Integer(
        load_default=DEFAULT_PAGE_SIZE,
        validate=ma.validate.Range(min=1, max=MAX_PAGE_SIZE),
        metadata={"description": f"Sayfadaki kayıt sayısı, en fazla {MAX_PAGE_SIZE}"},
    )

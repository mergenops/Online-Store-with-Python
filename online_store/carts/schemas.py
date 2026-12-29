import marshmallow as ma

from online_store.http_types import ObjectIdField

MAX_COUNT = 1000


class CartCountSchema(ma.Schema):
    count = ma.fields.Integer(
        required=True,
        strict=True,
        validate=ma.validate.Range(min=1, max=MAX_COUNT),
        metadata={"description": "Adet"},
    )


class CartAddSchema(CartCountSchema):
    product_id = ObjectIdField(required=True, metadata={"description": "Ürün kimliği"})


class CartItemSchema(ma.Schema):
    product_id = ma.fields.String(metadata={"description": "Ürün kimliği"})
    name = ma.fields.String(metadata={"description": "Ürün adı"})
    price = ma.fields.Float(metadata={"description": "Güncel birim fiyat"})
    count = ma.fields.Integer(metadata={"description": "Sepetteki adet"})
    total_price = ma.fields.Float(metadata={"description": "Fiyat x adet"})


class CartSchema(ma.Schema):
    items = ma.fields.List(
        ma.fields.Nested(CartItemSchema), metadata={"description": "Sepetteki ürünler"}
    )
    total_price = ma.fields.Float(metadata={"description": "Sepet toplamı"})

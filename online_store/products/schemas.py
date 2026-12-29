import marshmallow as ma

from online_store.http_types import ObjectIdField

MAX_NAME_LENGTH = 100
PRICE_PLACES = 2
MAX_PRICE = 1_000_000
MAX_STOCK = 1_000_000


class ProductCreateSchema(ma.Schema):
    name = ma.fields.String(
        required=True,
        validate=ma.validate.Length(min=1, max=MAX_NAME_LENGTH),
        metadata={"description": "Ürün adı, benzersiz"},
    )
    price = ma.fields.Decimal(
        required=True,
        places=PRICE_PLACES,
        validate=ma.validate.Range(min=0, min_inclusive=False, max=MAX_PRICE),
        metadata={"description": "Birim fiyat, iki ondalık", "type": "number"},
    )
    category_id = ObjectIdField(required=True, metadata={"description": "Kategori kimliği"})
    amount_in_stock = ma.fields.Integer(
        required=True,
        strict=True,
        validate=ma.validate.Range(min=1, max=MAX_STOCK),
        metadata={"description": "Stoğa eklenecek adet"},
    )


class ProductUpdateSchema(ProductCreateSchema):
    amount_in_stock = ma.fields.Integer(
        required=True,
        strict=True,
        validate=ma.validate.Range(min=0, max=MAX_STOCK),
        metadata={"description": "Yeni stok adedi, 0 olabilir"},
    )
    in_stock = ma.fields.Boolean(
        required=True, metadata={"description": "false ise ürün satışta görünmez"}
    )


class ProductSchema(ma.Schema):
    id = ma.fields.String(metadata={"description": "Ürün kimliği"})
    name = ma.fields.String(metadata={"description": "Ürün adı"})
    price = ma.fields.Float(metadata={"description": "Birim fiyat"})
    amount_in_stock = ma.fields.Integer(metadata={"description": "Stoktaki adet"})
    in_stock = ma.fields.Boolean(metadata={"description": "Ürün satışta mı"})
    category_id = ma.fields.String(metadata={"description": "Kategori kimliği"})
    category = ma.fields.String(metadata={"description": "Kategori adı"})


class ProductListSchema(ma.Schema):
    products = ma.fields.List(
        ma.fields.Nested(ProductSchema), metadata={"description": "Bu sayfadaki ürünler"}
    )
    total = ma.fields.Integer(metadata={"description": "Satıştaki toplam ürün sayısı"})

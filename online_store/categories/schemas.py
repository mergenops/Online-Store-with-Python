import marshmallow as ma

MAX_NAME_LENGTH = 50


class CategorySchema(ma.Schema):
    id = ma.fields.String(
        attribute="_id", dump_only=True, metadata={"description": "Kategori kimliği"}
    )
    name = ma.fields.String(
        required=True,
        validate=ma.validate.Length(min=1, max=MAX_NAME_LENGTH),
        metadata={"description": "Kategori adı, benzersiz"},
    )


class CategoryListSchema(ma.Schema):
    categories = ma.fields.List(
        ma.fields.Nested(CategorySchema), metadata={"description": "Bu sayfadaki kategoriler"}
    )
    total = ma.fields.Integer(metadata={"description": "Toplam kategori sayısı"})

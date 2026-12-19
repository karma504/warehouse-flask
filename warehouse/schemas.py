from decimal import Decimal

from marshmallow import Schema, fields, validate

from .sorting import SORTS

MAX_PRICE = Decimal("99999999.99")  # межа Numeric(10, 2)


class ProductSchema(Schema):
    """Один клас і на вхід, і на вихід. Валідатори повторюють обмеження бази."""

    id = fields.Int(dump_only=True)
    name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=150),  # String(150)
        metadata={"example": "Сир"},
    )
    category = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=100),  # String(100)
        metadata={"example": "Молочні продукти"},
    )
    weight_grams = fields.Int(
        required=True,
        validate=validate.Range(min=1, max=10_000_000),  # CHECK weight_grams > 0
        metadata={"example": 200},
    )
    expiry_date = fields.Date(required=True, metadata={"example": "2027-06-30"})
    price = fields.Decimal(
        required=True,
        places=2,
        as_string=True,  # "49.90", а не 49.9
        validate=validate.Range(min=0, max=MAX_PRICE),  # CHECK price >= 0, Numeric(10, 2)
        metadata={"example": "49.90"},
    )


class ProductPatchSchema(ProductSchema):
    """Порожній підклас: використовується як ProductPatchSchema(partial=True).

    Окреме ім'я потрібне, щоб у специфікації не з'явилась схема Product1.
    """


class ProductQuerySchema(Schema):
    q = fields.Str(
        validate=validate.Length(max=100),
        metadata={"description": "Пошук за назвою (без урахування регістру)"},
    )
    category = fields.Str(
        validate=validate.Length(max=100),
        metadata={"description": "Точна назва категорії"},
    )
    max_price = fields.Decimal(
        validate=validate.Range(min=0),
        metadata={"description": "Ціна не вища за вказану"},
    )
    sort = fields.Str(
        validate=validate.OneOf(list(SORTS)),
        load_default="id",
        metadata={"description": "Поле сортування; мінус на початку — за спаданням"},
    )


class ReplenishSchema(Schema):
    count = fields.Int(
        required=True,
        validate=validate.Range(min=1, max=100),
        metadata={"example": 5},
    )

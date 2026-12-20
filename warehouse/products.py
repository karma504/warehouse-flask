from flask.views import MethodView
from flask_smorest import Blueprint, abort
from sqlalchemy import func, select

from .extensions import db
from .generators import make_random_product
from .models import Product
from .schemas import (
    ProductPatchSchema, ProductQuerySchema, ProductSchema, ReplenishSchema,
)
from .sorting import SORTS

blp = Blueprint("products", __name__, url_prefix="/api/products",
                description="Товари на складі")


def get_product_or_404(product_id: int) -> Product:
    product = db.session.get(Product, product_id)
    if product is None:
        abort(404, message=f"Товар з id={product_id} не знайдено")
    return product


@blp.route("/")
class ProductList(MethodView):

    @blp.arguments(ProductQuerySchema, location="query")
    @blp.response(200, ProductSchema(many=True))
    @blp.paginate()
    def get(self, filters, pagination_parameters):
        """Список товарів з фільтрами, сортуванням і пагінацією"""
        stmt = select(Product)
        if filters.get("q"):
            stmt = stmt.where(Product.name.icontains(filters["q"], autoescape=True))
        if "category" in filters:
            stmt = stmt.where(Product.category == filters["category"])
        if "max_price" in filters:
            stmt = stmt.where(Product.price <= filters["max_price"])

        # total рахуємо по відфільтрованому запиті і до offset / limit
        pagination_parameters.item_count = db.session.scalar(
            select(func.count()).select_from(stmt.subquery()))

        # Product.id другим ключем: стабільний порядок між сторінками
        stmt = (stmt.order_by(SORTS[filters["sort"]], Product.id)
                    .offset(pagination_parameters.first_item)
                    .limit(pagination_parameters.page_size))
        return db.session.scalars(stmt).all()

    @blp.arguments(ProductSchema)
    @blp.response(201, ProductSchema)
    def post(self, data):
        """Створити товар"""
        product = Product(**data)
        db.session.add(product)
        db.session.commit()
        return product


@blp.route("/<int:product_id>")
class ProductDetail(MethodView):

    @blp.response(200, ProductSchema)
    def get(self, product_id):
        """Отримати один товар"""
        return get_product_or_404(product_id)

    @blp.arguments(ProductPatchSchema(partial=True))
    @blp.response(200, ProductSchema)
    def patch(self, data, product_id):
        """Змінити частину полів"""
        product = get_product_or_404(product_id)
        for field, value in data.items():
            setattr(product, field, value)
        db.session.commit()
        return product

    @blp.response(204)
    def delete(self, product_id):
        """Видалити товар"""
        product = get_product_or_404(product_id)
        db.session.delete(product)
        db.session.commit()


@blp.route("/replenish")
class ProductReplenish(MethodView):

    @blp.arguments(ReplenishSchema)
    @blp.response(201, ProductSchema(many=True))
    def post(self, data):
        """Масове поповнення: створити count випадкових товарів (1–100)"""
        products = [make_random_product() for _ in range(data["count"])]
        db.session.add_all(products)
        db.session.commit()  # один commit на всі записи
        return products

from flask import (
    Blueprint, abort, flash, redirect, render_template, request, url_for,
)
from sqlalchemy import func, select

from .extensions import db
from .generators import make_random_product
from .models import Product
from .sorting import SORTS

bp = Blueprint("main", __name__)

PER_PAGE = 20
DEFAULT_SORT = "id"

SORT_OPTIONS = [
    ("id", "ID ↑"), ("-id", "ID ↓"),
    ("name", "Назва А→Я"), ("-name", "Назва Я→А"),
    ("price", "Ціна ↑"), ("-price", "Ціна ↓"),
    ("expiry", "Термін ↑"), ("-expiry", "Термін ↓"),
    ("weight", "Вага ↑"), ("-weight", "Вага ↓"),
]


@bp.get("/")
def index():
    return redirect(url_for("main.products"))


@bp.get("/products")
def products():
    q = request.args.get("q", "").strip()
    sort = request.args.get("sort", DEFAULT_SORT)
    if sort not in SORTS:
        sort = DEFAULT_SORT
    page = request.args.get("page", 1, type=int)

    stmt = select(Product)
    if q:
        stmt = stmt.where(Product.name.icontains(q, autoescape=True))
    # Product.id в кінці робить порядок стабільним для пагінації
    stmt = stmt.order_by(SORTS[sort], Product.id)

    pagination = db.paginate(stmt, page=page, per_page=PER_PAGE, error_out=False)
    total = db.session.scalar(select(func.count()).select_from(Product))

    return render_template(
        "products.html",
        products=pagination.items,
        pagination=pagination,
        total=total,
        q=q,
        sort=sort,
        sort_options=SORT_OPTIONS,
        default_sort=DEFAULT_SORT,
    )


@bp.post("/replenish/<int:count>")
def replenish(count: int):
    if not 1 <= count <= 100:
        abort(400, description="Кількість має бути від 1 до 100.")
    db.session.add_all([make_random_product() for _ in range(count)])
    db.session.commit()  # один commit на всі записи
    flash(f"Додано {count} нових записів")
    return redirect(url_for("main.products"))

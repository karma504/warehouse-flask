from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from warehouse import create_app
from warehouse.config import TestConfig
from warehouse.extensions import db
from warehouse.models import Product


@pytest.fixture
def app():
    # Адресу бази передаємо аргументом: FLASK_SQLALCHEMY_DATABASE_URI з shell її не перекриє
    app = create_app(TestConfig, database_uri="sqlite://")
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def count_products(app) -> int:
    with app.app_context():
        return db.session.scalar(select(func.count()).select_from(Product))


def add_product(app, name="Сир", category="Молочні продукти", weight=200,
                price="49.9", expiry=date(2030, 1, 1)):
    with app.app_context():
        p = Product(name=name, category=category, weight_grams=weight,
                    expiry_date=expiry, price=Decimal(price))
        db.session.add(p)
        db.session.commit()
        return p.id

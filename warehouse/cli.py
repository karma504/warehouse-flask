import click
from sqlalchemy import delete, func, select

from .extensions import db
from .generators import make_random_product
from .models import Product

SEED_COUNT = 30


def register_cli(app):
    @app.cli.command("seed")
    @click.option("--reset", is_flag=True, help="Видалити всі товари й створити заново.")
    def seed(reset):
        """Заповнити склад початковими даними (30 товарів)."""
        if reset:
            db.session.execute(delete(Product))
        elif db.session.scalar(select(func.count()).select_from(Product)):
            click.echo("Склад не порожній — нічого не додано. Скористайтесь --reset.")
            return

        db.session.add_all([make_random_product() for _ in range(SEED_COUNT)])
        db.session.commit()
        click.echo(f"Додано {SEED_COUNT} товарів.")

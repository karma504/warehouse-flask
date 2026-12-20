"""Генерація випадкових товарів: спільна для `flask seed` і `/replenish`."""
import random
from datetime import date, timedelta
from decimal import Decimal

from .models import Product

CATALOG = {
    "Молочні продукти": ["Сир", "Молоко", "Йогурт", "Масло вершкове", "Кефір"],
    "Солодощі": ["Шоколад", "Печиво", "Цукерки", "Вафлі"],
    "Крупи": ["Гречка", "Рис", "Макарони", "Вівсянка"],
    "Випічка": ["Хліб", "Булочка", "Батон"],
    "Фрукти": ["Яблука", "Банани", "Груші"],
}
WEIGHTS_GRAMS = [100, 180, 200, 250, 350, 400, 500, 900, 1000]


def make_random_product() -> Product:
    category = random.choice(list(CATALOG))
    cents = random.randint(2000, 30000)  # 20.00 … 300.00 грн
    return Product(
        name=random.choice(CATALOG[category]),
        category=category,
        weight_grams=random.choice(WEIGHTS_GRAMS),
        expiry_date=date.today() + timedelta(days=random.randint(5, 365)),
        price=(Decimal(cents) / 100).quantize(Decimal("0.01")),
    )

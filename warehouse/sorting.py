"""Білий список сортувань: спільний для HTML-сторінок і JSON API."""
from .models import Product

# Значення ?sort= беремо лише звідси. getattr(Product, sort) не використовуємо.
SORTS = {
    "id": Product.id,
    "-id": Product.id.desc(),
    "name": Product.name,
    "-name": Product.name.desc(),
    "price": Product.price,
    "-price": Product.price.desc(),
    "expiry": Product.expiry_date,
    "-expiry": Product.expiry_date.desc(),
    "weight": Product.weight_grams,
    "-weight": Product.weight_grams.desc(),
}

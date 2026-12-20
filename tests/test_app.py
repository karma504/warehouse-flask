import pytest

from conftest import add_product, count_products
from warehouse import create_app
from warehouse.config import TestConfig


# --- /products -------------------------------------------------------------

def test_empty_db_shows_empty_message(client):
    r = client.get("/products")
    assert r.status_code == 200
    assert "Склад порожній" in r.get_data(as_text=True)


def test_product_is_listed_with_two_decimal_price(app, client):
    add_product(app, name="Сир", price="49.9")
    html = client.get("/products").get_data(as_text=True)
    assert "<td>Сир</td>" in html
    assert "49.90 грн" in html


def test_script_in_name_is_escaped(app, client):
    add_product(app, name="<script>alert(1)</script>")
    html = client.get("/products").get_data(as_text=True)
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<script>alert(1)</script>" not in html


# --- /replenish ------------------------------------------------------------

def test_post_replenish_creates_exactly_count_and_redirects(app, client):
    r = client.post("/replenish/5")
    assert r.status_code == 302
    assert r.headers["Location"].endswith("/products")
    assert count_products(app) == 5


def test_replenish_flashes_message_after_redirect(client):
    r = client.post("/replenish/5", follow_redirects=True)
    assert r.status_code == 200
    assert "Додано 5 нових записів" in r.get_data(as_text=True)


def test_get_replenish_is_405_and_changes_nothing(app, client):
    r = client.get("/replenish/5")
    assert r.status_code == 405
    assert count_products(app) == 0


@pytest.mark.parametrize("count", [0, 101])
def test_replenish_out_of_range_is_400(app, client, count):
    r = client.post(f"/replenish/{count}")
    assert r.status_code == 400
    assert "від 1 до 100" in r.get_data(as_text=True)
    assert count_products(app) == 0


def test_replenish_negative_is_404_from_router(app, client):
    # <int:count> не збігається з "-1": відповідає роутер Werkzeug, до view справа не доходить
    r = client.post("/replenish/-1")
    assert r.status_code == 404
    assert count_products(app) == 0


# --- API -------------------------------------------------------------------

def test_api_price_is_string_and_cyrillic_is_not_escaped(app, client):
    pid = add_product(app, name="Сир", price="49.9")
    r = client.get(f"/api/products/{pid}")
    assert r.status_code == 200
    assert r.json["price"] == "49.90"
    assert "Сир" in r.get_data(as_text=True)  # не \u0421\u0438\u0440


def test_api_list(app, client):
    add_product(app, name="Сир")
    add_product(app, name="Рис", category="Крупи")
    r = client.get("/api/products/")
    assert r.status_code == 200
    assert [p["name"] for p in r.json] == ["Сир", "Рис"]


def test_api_missing_product_is_json_404(client):
    r = client.get("/api/products/999")
    assert r.status_code == 404
    assert r.is_json
    assert r.json["status"] == "Not Found"  # формат smorest
    assert "999" in r.json["message"]


def test_page_errors_stay_html_and_api_errors_are_json(client):
    page = client.get("/replenish/5")  # GET на POST-маршрут сторінки
    assert page.status_code == 405
    assert page.mimetype == "text/html"

    page = client.post("/replenish/0")
    assert page.status_code == 400
    assert page.mimetype == "text/html"

    api_err = client.get("/api/nothing-here")
    assert api_err.status_code == 404
    assert api_err.is_json and api_err.json["code"] == 404


# --- seed ------------------------------------------------------------------

def test_seed_twice_does_not_duplicate(app):
    runner = app.test_cli_runner()
    first = runner.invoke(args=["seed"])
    second = runner.invoke(args=["seed"])
    assert first.exit_code == 0 and second.exit_code == 0
    assert "не порожній" in second.output
    assert count_products(app) == 30


def test_seed_reset_recreates_thirty(app):
    runner = app.test_cli_runner()
    runner.invoke(args=["seed"])
    result = runner.invoke(args=["seed", "--reset"])
    assert result.exit_code == 0
    assert count_products(app) == 30


# --- пошук, сортування, пагінація ------------------------------------------

def test_search_filters_by_name(app, client):
    add_product(app, name="Сир")
    add_product(app, name="Молоко")
    html = client.get("/products", query_string={"q": "Сир"}).get_data(as_text=True)
    assert "<td>Сир</td>" in html
    assert "<td>Молоко</td>" not in html


def test_sort_by_price_desc_and_unknown_sort_does_not_crash(app, client):
    add_product(app, name="Дешевий", price="10")
    add_product(app, name="Дорогий", price="30")
    add_product(app, name="Середній", price="20")

    html = client.get("/products?sort=-price").get_data(as_text=True)
    assert html.index("Дорогий") < html.index("Середній") < html.index("Дешевий")

    r = client.get("/products?sort=name;DROP TABLE products")
    assert r.status_code == 200
    assert "Дешевий" in r.get_data(as_text=True)


def test_pagination_splits_pages_and_keeps_q_and_sort(app, client):
    for i in range(25):
        add_product(app, name=f"Apple {i}")
    page1 = client.get("/products?q=Apple&sort=-price").get_data(as_text=True)
    assert page1.count('<tr class="item">') == 20
    assert "page=2" in page1 and "q=Apple" in page1 and "sort=-price" in page1

    page2 = client.get("/products?q=Apple&sort=-price&page=2").get_data(as_text=True)
    assert page2.count('<tr class="item">') == 5


# --- конфіг ----------------------------------------------------------------

def test_explicit_database_uri_beats_environment(monkeypatch):
    monkeypatch.setenv("FLASK_SQLALCHEMY_DATABASE_URI", "sqlite:////nonexistent/x.db")
    app = create_app(TestConfig, database_uri="sqlite://")
    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite://"

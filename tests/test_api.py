import json

import pytest

from conftest import add_product, count_products
from warehouse.extensions import db
from warehouse.models import Product

VALID = {
    "name": "Сир",
    "category": "Молочні продукти",
    "weight_grams": 200,
    "expiry_date": "2030-01-01",
    "price": "49.90",
}


# --- POST ------------------------------------------------------------------

def test_post_valid_body_returns_201_and_saves(app, client):
    r = client.post("/api/products/", json=VALID)
    assert r.status_code == 201
    assert isinstance(r.json["id"], int)
    assert r.json["price"] == "49.90"
    assert r.json["name"] == "Сир"
    assert count_products(app) == 1
    with app.app_context():
        assert db.session.get(Product, r.json["id"]).category == "Молочні продукти"


def test_post_several_invalid_fields_report_each_field(app, client):
    body = {
        "name": "x" * 151,           # довше за String(150)
        "category": "x" * 101,       # довше за String(100)
        "weight_grams": 0,           # CHECK weight_grams > 0
        "expiry_date": "не дата",
        "price": "-5",               # CHECK price >= 0
    }
    r = client.post("/api/products/", json=body)
    assert r.status_code == 422
    assert set(r.json["errors"]["json"]) == set(body)
    assert count_products(app) == 0


def test_post_missing_required_field_is_422(client):
    body = {k: v for k, v in VALID.items() if k != "price"}
    r = client.post("/api/products/", json=body)
    assert r.status_code == 422
    assert set(r.json["errors"]["json"]) == {"price"}


def test_post_unknown_field_is_422(app, client):
    r = client.post("/api/products/", json={**VALID, "is_admin": True})
    assert r.status_code == 422
    assert set(r.json["errors"]["json"]) == {"is_admin"}
    assert count_products(app) == 0


def test_post_id_in_body_is_422(app, client):
    r = client.post("/api/products/", json={**VALID, "id": 777})
    assert r.status_code == 422
    assert set(r.json["errors"]["json"]) == {"id"}
    assert count_products(app) == 0


def test_post_form_encoded_body_is_not_accepted(app, client):
    r = client.post("/api/products/", data=VALID)  # application/x-www-form-urlencoded
    assert r.status_code == 422
    assert count_products(app) == 0


# --- PATCH -----------------------------------------------------------------

def test_patch_changes_only_sent_field(app, client):
    pid = add_product(app, name="Сир", category="Молочні продукти", weight=200,
                      price="49.9")
    before = client.get(f"/api/products/{pid}").json
    r = client.patch(f"/api/products/{pid}", json={"price": "60"})
    assert r.status_code == 200
    after = client.get(f"/api/products/{pid}").json
    assert after["price"] == "60.00"
    assert {k: v for k, v in after.items() if k != "price"} == \
           {k: v for k, v in before.items() if k != "price"}


def test_patch_invalid_value_is_422_and_changes_nothing(app, client):
    pid = add_product(app, price="49.9")
    r = client.patch(f"/api/products/{pid}", json={"price": "-1"})
    assert r.status_code == 422
    assert set(r.json["errors"]["json"]) == {"price"}
    assert client.get(f"/api/products/{pid}").json["price"] == "49.90"


def test_patch_unknown_field_is_422(app, client):
    pid = add_product(app)
    r = client.patch(f"/api/products/{pid}", json={"is_admin": True})
    assert r.status_code == 422
    assert set(r.json["errors"]["json"]) == {"is_admin"}


# --- DELETE / 404 ----------------------------------------------------------

def test_delete_returns_204_then_get_is_404(app, client):
    pid = add_product(app)
    r = client.delete(f"/api/products/{pid}")
    assert r.status_code == 204
    assert r.get_data() == b""
    assert client.get(f"/api/products/{pid}").status_code == 404
    assert count_products(app) == 0


@pytest.mark.parametrize("method", ["get", "patch", "delete"])
def test_missing_product_is_json_404_with_id(client, method):
    kwargs = {"json": {"price": "1"}} if method == "patch" else {}
    r = getattr(client, method)("/api/products/4242", **kwargs)
    assert r.status_code == 404
    assert r.is_json
    assert "4242" in r.json["message"]


# --- список: пагінація, фільтри, сортування --------------------------------

def test_pagination_page_two_of_25(app, client):
    for i in range(25):
        add_product(app, name=f"Товар {i}")
    r = client.get("/api/products/?page=2&page_size=10")
    assert r.status_code == 200
    assert len(r.json) == 10
    meta = json.loads(r.headers["X-Pagination"])
    assert meta["total"] == 25
    assert meta["page"] == 2
    assert meta["total_pages"] == 3


def test_default_page_size_is_ten(app, client):
    for i in range(12):
        add_product(app, name=f"Товар {i}")
    r = client.get("/api/products/")
    assert len(r.json) == 10
    assert json.loads(r.headers["X-Pagination"])["total"] == 12


def test_pages_do_not_overlap(app, client):
    for i in range(25):
        add_product(app, name="Однакова назва", price="10")
    ids = []
    for page in (1, 2, 3):
        r = client.get(f"/api/products/?sort=price&page={page}&page_size=10")
        ids += [p["id"] for p in r.json]
    assert len(ids) == 25 and len(set(ids)) == 25


def test_page_size_above_limit_is_422(client):
    r = client.get("/api/products/?page_size=1000")
    assert r.status_code == 422
    assert "page_size" in r.json["errors"]["query"]


def test_unknown_sort_is_422(client):
    r = client.get("/api/products/?sort=name;DROP TABLE products")
    assert r.status_code == 422
    assert "sort" in r.json["errors"]["query"]


def test_filter_sort_and_total_work_together(app, client):
    add_product(app, name="Дешевий сир", category="Молочні продукти", price="100")
    add_product(app, name="Середній сир", category="Молочні продукти", price="300")
    add_product(app, name="Дорогий сир", category="Молочні продукти", price="900")
    add_product(app, name="Рис", category="Крупи", price="200")
    add_product(app, name="Ще сир", category="Молочні продукти", price="450")

    r = client.get("/api/products/", query_string={
        "category": "Молочні продукти", "max_price": "500",
        "sort": "-price", "page": 1, "page_size": 2,
    })
    assert r.status_code == 200
    assert [p["name"] for p in r.json] == ["Ще сир", "Середній сир"]
    # total — по відфільтрованому запиту (3 записи), а не по всій таблиці (5)
    assert json.loads(r.headers["X-Pagination"])["total"] == 3


def test_search_by_name_filters_and_counts(app, client):
    add_product(app, name="Сир")
    add_product(app, name="Молоко")
    r = client.get("/api/products/?q=Сир")
    assert [p["name"] for p in r.json] == ["Сир"]
    assert json.loads(r.headers["X-Pagination"])["total"] == 1


# --- масове поповнення (вища оцінка) ---------------------------------------

def test_api_replenish_creates_count_products(app, client):
    r = client.post("/api/products/replenish", json={"count": 5})
    assert r.status_code == 201
    assert len(r.json) == 5
    assert count_products(app) == 5


def test_api_replenish_get_is_405_json(client):
    r = client.get("/api/products/replenish")
    assert r.status_code == 405
    assert r.is_json


@pytest.mark.parametrize("count", [0, 101])
def test_api_replenish_out_of_range_is_422(app, client, count):
    r = client.post("/api/products/replenish", json={"count": count})
    assert r.status_code == 422
    assert set(r.json["errors"]["json"]) == {"count"}
    assert count_products(app) == 0


# --- специфікація ----------------------------------------------------------

def test_openapi_paths_are_exactly_ours(client):
    spec = client.get("/openapi.json").json
    # smorest додає до шляху з параметром ключ "parameters": беремо лише HTTP-методи
    http = {"get", "post", "put", "patch", "delete"}

    def methods(path):
        return set(spec["paths"][path]) & http

    assert set(spec["paths"]) == {
        "/api/products/",
        "/api/products/{product_id}",
        "/api/products/replenish",
    }
    assert methods("/api/products/") == {"get", "post"}
    assert methods("/api/products/{product_id}") == {"get", "patch", "delete"}
    assert methods("/api/products/replenish") == {"post"}


def test_openapi_product_schema_marks_id_readonly_and_price_required(client):
    schemas = client.get("/openapi.json").json["components"]["schemas"]
    product = schemas["Product"]
    assert product["properties"]["id"]["readOnly"] is True
    assert "price" in product["required"]
    assert "Product1" not in schemas  # PATCH використовує окремий клас


def test_swagger_ui_is_served(client):
    r = client.get("/docs")
    assert r.status_code == 200

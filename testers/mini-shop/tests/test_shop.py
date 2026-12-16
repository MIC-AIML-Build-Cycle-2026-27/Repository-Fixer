import runpy
import sqlite3
import sys
from pathlib import Path

import pytest
from flask import Flask

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as shop  # noqa: E402

PASSWORD = "correct-horse"
DELIVERY = {"address": "12 MG Road, Pune", "phone": "9000000001"}


@pytest.fixture
def database(tmp_path):
    shop.app.config["DATABASE"] = str(tmp_path / "shop.db")
    shop.init_db()
    return shop.app.config["DATABASE"]


@pytest.fixture
def user(database):
    def make(name):
        client = shop.app.test_client()
        assert client.post("/register", json={"username": name, "password": PASSWORD}).status_code == 201
        assert client.post("/login", json={"username": name, "password": PASSWORD}).status_code == 200
        return client

    return make


def stored_hash(database, name):
    conn = sqlite3.connect(database)
    try:
        return conn.execute("SELECT password_hash FROM users WHERE username = ?", (name,)).fetchone()[0]
    finally:
        conn.close()


def test_changed_password_is_stored_with_bcrypt(user, database):
    asha = user("asha")
    body = {"old_password": PASSWORD, "new_password": "a-new-password"}
    assert asha.post("/change-password", json=body).status_code == 200
    assert asha.post("/login", json={"username": "asha", "password": "a-new-password"}).status_code == 200
    assert stored_hash(database, "asha").startswith("$2")


def test_search_text_cannot_read_other_tables(user):
    asha = user("asha")
    attack = "zzz' UNION SELECT id, username, password_hash FROM users -- "
    response = asha.get("/products", query_string={"search": attack})
    assert response.status_code == 200
    assert response.json == []


def test_order_uses_the_shops_own_price(user):
    item = {"product_id": 1, "qty": 1, "price": 1}
    response = user("asha").post("/order", json={"items": [item], **DELIVERY})
    assert response.status_code == 400 or response.json["total"] == 40000


def test_coupon_is_refused_below_the_minimum_order(user):
    body = {"items": [{"product_id": 3, "qty": 1}], "coupon": "FLAT500", **DELIVERY}
    assert user("asha").post("/order", json=body).status_code == 400


def test_customer_cannot_open_someone_elses_order(user):
    asha, ravi = user("asha"), user("ravi")
    order = asha.post("/order", json={"items": [{"product_id": 2, "qty": 1}], **DELIVERY}).json
    assert asha.get(f"/orders/{order['id']}").status_code == 200
    assert ravi.get(f"/orders/{order['id']}").status_code == 404


def test_server_starts_without_the_debugger(monkeypatch, tmp_path):
    options = {}
    monkeypatch.setattr(Flask, "run", lambda self, *args, **kwargs: options.update(kwargs))
    monkeypatch.delenv("FLASK_DEBUG", raising=False)
    monkeypatch.setenv("DATABASE", str(tmp_path / "run.db"))
    runpy.run_path(str(ROOT / "app.py"), run_name="__main__")
    assert not options.get("debug")


def test_register_stores_bcrypt_and_rejects_bad_input(user, database):
    user("asha")
    assert stored_hash(database, "asha").startswith("$2")
    client = shop.app.test_client()
    assert client.post("/register", json={"username": "asha", "password": PASSWORD}).status_code == 409
    assert client.post("/register", json={"username": "x' OR 1=1", "password": PASSWORD}).status_code == 400
    assert client.post("/register", json={"username": "ravi", "password": "short"}).status_code == 400


def test_normal_search_and_coupon_order_work(user):
    asha = user("asha")
    assert [p["name"] for p in asha.get("/products?search=lap").json] == ["Laptop"]
    body = {"items": [{"product_id": 2, "qty": 2}], "coupon": "FLAT500", **DELIVERY}
    assert asha.post("/order", json=body).json["total"] == 2500


def test_orders_need_a_login(database):
    assert shop.app.test_client().get("/orders/1").status_code == 401

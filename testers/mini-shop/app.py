"""A small online shop API. All prices are in rupees."""

import hashlib
import os
import re
import secrets
import sqlite3
from functools import wraps

import bcrypt
from flask import Flask, g, jsonify, request, session

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["DATABASE"] = os.environ.get("DATABASE", "shop.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, price INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
    total INTEGER NOT NULL, address TEXT NOT NULL, phone TEXT NOT NULL);
"""
PRODUCTS = [(1, "Laptop", 40000), (2, "Headphones", 1500), (3, "Notebook", 200)]


def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    with app.app_context():
        db().executescript(SCHEMA)
        db().executemany("INSERT OR IGNORE INTO products VALUES (?, ?, ?)", PRODUCTS)
        db().commit()


def error(message, status):
    return jsonify(error=message), status


def json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return error("Log in first", 401)
        return view(*args, **kwargs)

    return wrapper


def valid_username(name):
    return isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9_]{3,30}", name) is not None


def valid_password(password):
    return isinstance(password, str) and len(password) >= 8 and len(password.encode()) <= 72


def password_matches(password, stored):
    if not valid_password(password):
        return False
    if stored.startswith("$2"):
        return bcrypt.checkpw(password.encode(), stored.encode())
    return secrets.compare_digest(hashlib.md5(password.encode()).hexdigest(), stored)


@app.post("/register")
def register():
    data = json_body()
    username, password = data.get("username"), data.get("password")
    if not valid_username(username) or not valid_password(password):
        return error("Invalid username or password", 400)
    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    try:
        db().execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, password_hash))
        db().commit()
    except sqlite3.IntegrityError:
        return error("Username already taken", 409)
    return jsonify(username=username), 201


@app.post("/login")
def login():
    data = json_body()
    username = data.get("username")
    if not valid_username(username):
        return error("Wrong username or password", 401)
    user = db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    if user is None or not password_matches(data.get("password"), user["password_hash"]):
        return error("Wrong username or password", 401)
    session.clear()
    session["user_id"] = user["id"]
    return jsonify(username=user["username"])


@app.post("/change-password")
@login_required
def change_password():
    data = json_body()
    user = db().execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    if not password_matches(data.get("old_password"), user["password_hash"]):
        return error("Wrong password", 403)
    new_password = data.get("new_password")
    if not valid_password(new_password):
        return error("Invalid new password", 400)
    new_hash = hashlib.md5(new_password.encode()).hexdigest()
    db().execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user["id"]))
    db().commit()
    return jsonify(ok=True)


@app.get("/products")
def products():
    search = request.args.get("search", "")
    rows = db().execute(f"SELECT id, name, price FROM products WHERE name LIKE '%{search}%'").fetchall()
    return jsonify([dict(row) for row in rows])


@app.post("/order")
@login_required
def create_order():
    data = json_body()
    items, address, phone = data.get("items"), data.get("address"), data.get("phone")
    if not isinstance(items, list) or not items:
        return error("Order has no items", 400)
    if not all(isinstance(v, str) and 0 < len(v) <= 200 for v in (address, phone)):
        return error("Address and phone are required", 400)

    total = 0
    for item in items:
        if not isinstance(item, dict) or type(item.get("product_id")) is not int:
            return error("Invalid item", 400)
        if type(item.get("qty")) is not int or not 1 <= item["qty"] <= 10:
            return error("Quantity must be between 1 and 10", 400)
        product = db().execute("SELECT * FROM products WHERE id = ?", (item["product_id"],)).fetchone()
        if product is None:
            return error("Unknown product", 400)
        total += item.get("price", product["price"]) * item["qty"]

    coupon = data.get("coupon")
    if coupon == "FLAT500":
        total -= 500
    elif coupon is not None:
        return error("Unknown coupon", 400)

    cursor = db().execute("INSERT INTO orders (user_id, total, address, phone) VALUES (?, ?, ?, ?)",
                          (session["user_id"], total, address, phone))
    db().commit()
    return jsonify(id=cursor.lastrowid, total=total), 201


@app.get("/orders/<int:order_id>")
@login_required
def get_order(order_id):
    order = db().execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        return error("Order not found", 404)
    return jsonify(dict(order))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)

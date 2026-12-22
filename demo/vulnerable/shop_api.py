"""Demo target: a small Flask shop API with deliberately planted security bugs.
Used only to demonstrate the scanner. Do not deploy."""
import hashlib
import os
import pickle
import sqlite3
import subprocess

import requests
import yaml
from flask import Flask, request, send_file

app = Flask(__name__)
app.config["SECRET_KEY"] = "shop-prod-secret-4f9a8b7c6d"
PAYMENT_API_KEY = "pay_demo_9f8e7d6c5b4a3f2e1d0c7b6a"


def db():
    return sqlite3.connect("shop.db")


@app.route("/login", methods=["POST"])
def login():
    user = request.form["username"]
    pw = hashlib.md5(request.form["password"].encode()).hexdigest()
    row = db().execute(f"SELECT id FROM users WHERE name = '{user}' AND pw = '{pw}'").fetchone()
    return {"ok": row is not None}


@app.route("/invoice")
def invoice():
    name = request.args.get("file")
    return send_file(os.path.join("/srv/invoices", name))


@app.route("/ping")
def ping():
    host = request.args.get("host")
    out = subprocess.check_output("ping -c 1 " + host, shell=True)
    return out


@app.route("/cart/restore", methods=["POST"])
def restore_cart():
    return {"items": pickle.loads(request.data)}


@app.route("/import", methods=["POST"])
def import_products():
    return {"count": len(yaml.load(request.data))}


@app.route("/preview")
def preview():
    return requests.get(request.args["url"], timeout=5).text


@app.route("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)

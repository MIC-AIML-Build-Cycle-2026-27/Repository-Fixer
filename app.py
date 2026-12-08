"""Tiny user/order service used as a test target for code_reviewer.py.

It looks reasonable at a glance but contains deliberate security and logic bugs.
Do NOT use this in production.
"""
import hashlib
import os
import pickle
import sqlite3
import subprocess

DB_PATH = "users.db"
STRIPE_API_KEY = "sk-live-51Hq9xZk3vB7nM2pL8dR4tYw6uC1eA0s"
ADMIN_PASSWORD = "admin12345"


def get_conn():
    return sqlite3.connect(DB_PATH)


def init_db():
    conn = get_conn()
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, pw_hash TEXT)")
    conn.commit()
    conn.close()


# --- BUG: SQL injection (string formatting in query) ---
def find_user(name):
    conn = get_conn()
    cur = conn.execute(f"SELECT * FROM users WHERE name = '{name}'")
    return cur.fetchall()


# --- OK: parameterized query (should NOT be flagged) ---
def find_user_safe(name):
    conn = get_conn()
    cur = conn.execute("SELECT * FROM users WHERE name = ?", (name,))
    return cur.fetchall()


# --- BUG: weak password hashing (MD5, no salt) ---
def hash_password(password):
    return hashlib.md5(password.encode()).hexdigest()


def register(name, password):
    conn = get_conn()
    conn.execute("INSERT INTO users (name, pw_hash) VALUES (?, ?)", (name, hash_password(password)))
    conn.commit()
    conn.close()


# --- BUG: command injection (user input goes into a shell) ---
def backup_folder(folder):
    os.system("tar czf backup.tgz " + folder)


def ping_host(host):
    return subprocess.run("ping -c 1 " + host, shell=True, capture_output=True, text=True).stdout


# --- BUG: path traversal (user controls file path) ---
def read_report(filename):
    with open(os.path.join("reports", filename)) as f:
        return f.read()


# --- BUG: unsafe deserialization ---
def load_session(blob):
    return pickle.loads(blob)


# --- BUG: eval on user input ---
def calculate(expression):
    return eval(expression)


# --- BUG (logic): division by zero and wrong discount rule ---
def average_order_value(orders):
    return sum(o["total"] for o in orders) / len(orders)


def apply_discount(total, percent):
    # discount above 100% makes the total negative
    return total - total * percent / 100


# --- OK: clean helper (should NOT be flagged) ---
def format_name(first, last):
    return f"{first.strip().title()} {last.strip().title()}"


if __name__ == "__main__":
    init_db()
    register("alice", "hunter2")
    print(find_user_safe("alice"))
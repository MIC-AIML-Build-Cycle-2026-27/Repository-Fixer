import { randomBytes } from "node:crypto";
import { PGlite } from "@electric-sql/pglite";

// All amounts are in paise (100 paise = 1 rupee).
const SCHEMA = `
  CREATE TABLE users (id SERIAL PRIMARY KEY, name TEXT NOT NULL);
  CREATE TABLE sessions (token TEXT PRIMARY KEY, user_id INT NOT NULL REFERENCES users(id));
  CREATE TABLE products (
    id INT PRIMARY KEY, name TEXT NOT NULL, price_paise INT NOT NULL, stock INT NOT NULL);
  CREATE TABLE coupons (
    code TEXT PRIMARY KEY, discount_paise INT NOT NULL, min_total_paise INT NOT NULL,
    used BOOLEAN NOT NULL DEFAULT false);
  CREATE TABLE cart_items (
    user_id INT NOT NULL REFERENCES users(id), product_id INT NOT NULL REFERENCES products(id),
    qty INT NOT NULL, unit_price_paise INT NOT NULL, PRIMARY KEY (user_id, product_id));
  CREATE TABLE orders (
    id SERIAL PRIMARY KEY, user_id INT NOT NULL REFERENCES users(id), total_paise INT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending', address TEXT NOT NULL, phone TEXT NOT NULL,
    gateway_order_id TEXT UNIQUE NOT NULL, payment_id TEXT);
  CREATE TABLE order_items (
    order_id INT NOT NULL REFERENCES orders(id), product_id INT NOT NULL REFERENCES products(id),
    qty INT NOT NULL);
  CREATE TABLE shipments (id SERIAL PRIMARY KEY, order_id INT NOT NULL REFERENCES orders(id));
  CREATE TABLE processed_events (event_id TEXT PRIMARY KEY);

  INSERT INTO products VALUES
    (1, 'Phone', 5000000, 5), (2, 'Headphones', 150000, 20), (3, 'Limited Sneakers', 900000, 1);
  INSERT INTO coupons (code, discount_paise, min_total_paise) VALUES ('WELCOME500', 50000, 100000);
`;

export async function createDb() {
  const db = new PGlite();
  await db.exec(SCHEMA);
  return db;
}

export async function createUser(db, name) {
  const { rows } = await db.query("INSERT INTO users (name) VALUES ($1) RETURNING id", [name]);
  const token = randomBytes(24).toString("hex");
  await db.query("INSERT INTO sessions VALUES ($1, $2)", [token, rows[0].id]);
  return { id: rows[0].id, token };
}

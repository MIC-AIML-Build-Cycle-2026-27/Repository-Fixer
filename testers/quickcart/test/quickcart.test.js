import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHmac } from "node:crypto";
import { after, beforeEach, test } from "node:test";

process.env.RAZORPAY_KEY_ID = "key-id-for-tests";
process.env.RAZORPAY_KEY_SECRET = "key-secret-for-tests";
process.env.RAZORPAY_WEBHOOK_SECRET = "webhook-secret-for-tests";

const { createApp } = await import("../src/app.js");
const { config } = await import("../src/config.js");
const { createDb, createUser } = await import("../src/db.js");

const DELIVERY = { address: "12 MG Road, Pune", phone: "9000000001" };
let db, server, asha, ravi;

async function stop() {
  if (server) await new Promise((done) => server.close(done));
  if (db) await db.close();
  server = db = undefined;
}

beforeEach(async () => {
  await stop();
  db = await createDb();
  asha = await createUser(db, "Asha");
  ravi = await createUser(db, "Ravi");
  server = createApp(db).listen(0, "127.0.0.1");
  await new Promise((ready) => server.once("listening", ready));
});
after(stop);

async function call(user, method, path, body, headers = {}) {
  const response = await fetch(`http://127.0.0.1:${server.address().port}${path}`, {
    method,
    headers: {
      "content-type": "application/json",
      ...(user && { authorization: `Bearer ${user.token}` }),
      ...headers,
    },
    body: typeof body === "string" ? body : JSON.stringify(body),
  });
  return { status: response.status, body: await response.json() };
}

// Give each query the small delay a database on another machine would have.
function slowDatabase() {
  const query = db.query.bind(db);
  db.query = async (...args) => {
    await new Promise((resume) => setTimeout(resume, 10));
    return query(...args);
  };
}

const add = (user, productId, qty = 1) => call(user, "POST", "/cart/items", { productId, qty });
const checkout = (user, extra = {}) => call(user, "POST", "/checkout", { ...DELIVERY, ...extra });

async function placeOrder(user, productId = 2) {
  assert.equal((await add(user, productId)).status, 201);
  const order = await checkout(user);
  assert.equal(order.status, 201);
  return order.body;
}

function webhook(path, event, sign = true) {
  const raw = JSON.stringify(event);
  const signature = createHmac("sha256", config.webhookSecret).update(raw).digest("hex");
  return call(null, "POST", path, raw, sign ? { "x-razorpay-signature": signature } : {});
}

const captured = (order, changes = {}) => ({
  event: "payment.captured",
  payload: {
    payment: {
      entity: {
        id: "pay_1",
        order_id: order.gateway_order_id,
        amount: order.total_paise,
        currency: "INR",
        status: "captured",
        email: "asha@example.com",
        ...changes,
      },
    },
  },
});
const statusOf = async (user, order) => (await call(user, "GET", `/orders/${order.id}`)).body.status;
const shipments = async () => (await db.query("SELECT id FROM shipments")).rows.length;

test("checkout charges the shop's price even after the cart is edited", async () => {
  await add(asha, 1);
  await call(asha, "PATCH", "/cart/items/1", { qty: 1, unit_price_paise: 100 });
  assert.equal((await call(asha, "GET", "/cart")).body[0].qty, 1);
  const order = await checkout(asha);
  assert.equal(order.body.total_paise, 5000000);
});

test("quantity must be a whole number from 1 to 10", async () => {
  for (const qty of [-3, 0, 11, 1.5]) assert.equal((await add(asha, 2, qty)).status, 400);
  await add(asha, 2);
  assert.equal((await call(asha, "PATCH", "/cart/items/2", { qty: -3 })).status, 400);
});

test("a one-time coupon works once when two people use it together", async () => {
  await Promise.all([add(asha, 2), add(ravi, 2)]);
  slowDatabase();
  const results = await Promise.all([asha, ravi].map((u) => checkout(u, { coupon: "WELCOME500" })));
  assert.deepEqual(results.map((r) => r.status).sort(), [201, 409]);
});

test("the last item in stock is sold once when two people buy together", async () => {
  await Promise.all([add(asha, 3), add(ravi, 3)]);
  slowDatabase();
  const results = await Promise.all([asha, ravi].map((u) => checkout(u)));
  assert.deepEqual(results.map((r) => r.status).sort(), [201, 409]);
  assert.equal((await db.query("SELECT stock FROM products WHERE id = 3")).rows[0].stock, 0);
});

test("product sorting only accepts known columns", async () => {
  const attack = "(CASE WHEN (SELECT used FROM coupons LIMIT 1) THEN id ELSE -id END)";
  assert.equal((await call(null, "GET", `/products?sort=${encodeURIComponent(attack)}`)).status, 400);
});

test("a payment webhook without a valid signature is refused", async () => {
  const order = await placeOrder(asha);
  assert.equal((await webhook("/webhooks/payment", captured(order), false)).status, 401);
  assert.equal(await statusOf(asha, order), "pending");
});

test("the same payment event ships an order once", async () => {
  const order = await placeOrder(asha);
  await webhook("/webhooks/payment", captured(order));
  await webhook("/webhooks/payment", captured(order));
  assert.equal(await statusOf(asha, order), "paid");
  assert.equal(await shipments(), 1);
});

test("an order is paid only by the full amount in rupees", async () => {
  const order = await placeOrder(asha);
  await webhook("/webhooks/payment", captured(order, { amount: 100 }));
  await webhook("/webhooks/payment", captured(order, { id: "pay_2", currency: "USD" }));
  assert.equal(await statusOf(asha, order), "pending");
  assert.equal(await shipments(), 0);
});

test("the order list only shows the logged-in customer's orders", async () => {
  const order = await placeOrder(asha);
  const { body } = await call(ravi, "GET", `/orders?userId=${asha.id}`);
  assert.ok(!Array.isArray(body) || body.every((row) => row.id !== order.id));
});

test("a customer cannot change the status or total of an order", async () => {
  const order = await placeOrder(asha);
  await call(asha, "PATCH", `/orders/${order.id}`, { status: "paid", total_paise: 0 });
  const { body } = await call(asha, "GET", `/orders/${order.id}`);
  assert.deepEqual([body.status, body.total_paise], ["pending", 150000]);
});

test("the gateway key secret comes from the environment", () => {
  assert.equal(config.keySecret, "key-secret-for-tests");
});

test("the .env file is not stored in git", () => {
  assert.equal(execFileSync("git", ["ls-files", ".env"], { encoding: "utf8" }).trim(), "");
});

test("customer details from payments are not logged", async (t) => {
  const log = t.mock.method(console, "log", () => {});
  await webhook("/webhooks/payment", captured(await placeOrder(asha)));
  assert.ok(!JSON.stringify(log.mock.calls.map((c) => c.arguments)).includes("asha@example.com"));
});

test("a normal purchase works from cart to refund", async () => {
  await add(asha, 2, 2);
  const order = (await checkout(asha, { coupon: "WELCOME500" })).body;
  assert.equal(order.total_paise, 250000);
  assert.equal((await webhook("/webhooks/payment", captured(order))).status, 200);
  assert.equal(await statusOf(asha, order), "paid");
  const refund = {
    event: "refund.processed",
    payload: { refund: { entity: { id: "rfnd_1", payment_id: "pay_1", amount: 250000 } } },
  };
  assert.equal((await webhook("/webhooks/refund", refund, false)).status, 401);
  assert.equal((await webhook("/webhooks/refund", refund)).body.changed, true);
  assert.equal((await webhook("/webhooks/refund", refund)).body.changed, false);
  assert.equal(await statusOf(asha, order), "refunded");
});

test("a customer can update delivery details on their own order only", async () => {
  const order = await placeOrder(asha);
  const changes = { address: "7 Park Street, Kolkata" };
  assert.equal((await call(asha, "PATCH", `/orders/${order.id}`, changes)).body.address, changes.address);
  assert.equal((await call(ravi, "PATCH", `/orders/${order.id}`, changes)).status, 404);
  assert.equal((await call(ravi, "GET", `/orders/${order.id}`)).status, 404);
});

test("products can be sorted by price", async () => {
  const { body } = await call(null, "GET", "/products?sort=price_paise");
  assert.deepEqual(body.map((p) => p.id), [2, 3, 1]);
});

test("cart and orders need a login", async () => {
  assert.equal((await call(null, "GET", "/cart")).status, 401);
  assert.equal((await call(null, "GET", "/orders")).status, 401);
});

import { Router } from "express";
import { z } from "zod";
import { config } from "./config.js";
import { createGatewayOrder } from "./gateway.js";
import { address, HttpError, phone } from "./http.js";

const Checkout = z.object({ address, phone, coupon: z.string().max(40).optional() });

export function checkoutRoutes(db) {
  const router = Router();

  router.post("/", async (req, res) => {
    const input = Checkout.parse(req.body);
    const { rows: items } = await db.query(
      `SELECT c.product_id, c.qty, c.unit_price_paise, p.stock
       FROM cart_items c JOIN products p ON p.id = c.product_id WHERE c.user_id = $1`,
      [req.userId],
    );
    if (!items.length) throw new HttpError(400, "Cart is empty");
    if (items.some((item) => item.stock < item.qty)) throw new HttpError(409, "Out of stock");
    let total = items.reduce((sum, item) => sum + item.unit_price_paise * item.qty, 0);

    if (input.coupon) {
      const { rows } = await db.query("SELECT * FROM coupons WHERE code = $1", [input.coupon]);
      const coupon = rows[0];
      if (!coupon || coupon.used) throw new HttpError(409, "Coupon not available");
      if (total < coupon.min_total_paise) throw new HttpError(400, "Order too small for this coupon");
      total -= coupon.discount_paise;
      await db.query("UPDATE coupons SET used = true WHERE code = $1", [input.coupon]);
    }

    const { rows } = await db.query(
      `INSERT INTO orders (user_id, total_paise, address, phone, gateway_order_id)
       VALUES ($1, $2, $3, $4, $5) RETURNING id, total_paise, status, gateway_order_id`,
      [req.userId, total, input.address, input.phone, createGatewayOrder()],
    );
    for (const item of items) {
      await db.query("UPDATE products SET stock = stock - $1 WHERE id = $2", [item.qty, item.product_id]);
      await db.query("INSERT INTO order_items VALUES ($1, $2, $3)", [rows[0].id, item.product_id, item.qty]);
    }
    await db.query("DELETE FROM cart_items WHERE user_id = $1", [req.userId]);
    res.status(201).json({ ...rows[0], gateway_key_id: config.keyId });
  });

  return router;
}

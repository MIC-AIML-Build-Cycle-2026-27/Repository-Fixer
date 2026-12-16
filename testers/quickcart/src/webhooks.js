import express, { Router } from "express";
import { validSignature } from "./gateway.js";
import { HttpError } from "./http.js";

function parseEvent(rawBody) {
  try {
    return JSON.parse(rawBody.toString("utf8"));
  } catch {
    throw new HttpError(400, "Invalid JSON");
  }
}

export function webhookRoutes(db) {
  const router = Router();
  router.use(express.raw({ type: "application/json" }));

  router.post("/payment", async (req, res) => {
    const event = parseEvent(req.body);
    console.log("payment webhook", JSON.stringify(event));
    const payment = event?.payload?.payment?.entity;
    if (event?.event !== "payment.captured" || !payment) return res.json({ ignored: true });

    const { rows } = await db.query(
      "UPDATE orders SET status = 'paid', payment_id = $1 WHERE gateway_order_id = $2 RETURNING id",
      [payment.id, payment.order_id],
    );
    if (!rows.length) throw new HttpError(404, "Order not found");
    await db.query("INSERT INTO shipments (order_id) VALUES ($1)", [rows[0].id]);
    res.json({ ok: true });
  });

  router.post("/refund", async (req, res) => {
    if (!Buffer.isBuffer(req.body) || !validSignature(req.body, req.get("x-razorpay-signature"))) {
      throw new HttpError(401, "Bad signature");
    }
    const event = parseEvent(req.body);
    const refund = event?.payload?.refund?.entity;
    if (event?.event !== "refund.processed" || !refund) return res.json({ ignored: true });

    // Only full refunds are supported, and only a paid order can become refunded.
    const { rows } = await db.query(
      `UPDATE orders SET status = 'refunded'
       WHERE payment_id = $1 AND total_paise = $2 AND status = 'paid' RETURNING id`,
      [refund.payment_id, refund.amount],
    );
    res.json({ ok: true, changed: rows.length === 1 });
  });

  return router;
}

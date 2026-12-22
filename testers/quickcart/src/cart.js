import { Router } from "express";
import { HttpError, parseId } from "./http.js";

export function cartRoutes(db) {
  const router = Router();

  router.get("/", async (req, res) => {
    const { rows } = await db.query(
      "SELECT product_id, qty, unit_price_paise FROM cart_items WHERE user_id = $1 ORDER BY product_id",
      [req.userId],
    );
    res.json(rows);
  });

  router.post("/items", async (req, res) => {
    const productId = parseId(req.body?.productId);
    const { qty } = req.body;
    const { rows } = await db.query("SELECT price_paise FROM products WHERE id = $1", [productId]);
    if (!rows.length) throw new HttpError(404, "Unknown product");
    await db.query(
      `INSERT INTO cart_items (user_id, product_id, qty, unit_price_paise) VALUES ($1, $2, $3, $4)
       ON CONFLICT (user_id, product_id) DO UPDATE SET qty = EXCLUDED.qty`,
      [req.userId, productId, qty, rows[0].price_paise],
    );
    res.status(201).json({ productId, qty });
  });

  router.patch("/items/:productId", async (req, res) => {
    const productId = parseId(req.params.productId);
    const found = await db.query(
      "SELECT qty, unit_price_paise FROM cart_items WHERE user_id = $1 AND product_id = $2",
      [req.userId, productId],
    );
    if (!found.rows.length) throw new HttpError(404, "Not in cart");
    const item = { ...found.rows[0], ...req.body };
    await db.query(
      "UPDATE cart_items SET qty = $1, unit_price_paise = $2 WHERE user_id = $3 AND product_id = $4",
      [item.qty, item.unit_price_paise, req.userId, productId],
    );
    res.json({ productId, qty: item.qty });
  });

  return router;
}

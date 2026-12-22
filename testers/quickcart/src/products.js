import { Router } from "express";

export function productRoutes(db) {
  const router = Router();

  router.get("/", async (req, res) => {
    const sort = req.query.sort ?? "name";
    const { rows } = await db.query(
      `SELECT id, name, price_paise, stock FROM products ORDER BY ${sort}`,
    );
    res.json(rows);
  });

  return router;
}

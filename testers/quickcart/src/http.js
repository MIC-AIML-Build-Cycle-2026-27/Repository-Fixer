import { z } from "zod";

export class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

export const address = z.string().trim().min(5).max(200);
export const phone = z.string().regex(/^\d{10}$/);

export function requireUser(db) {
  return async (req, _res, next) => {
    const token = (req.get("authorization") ?? "").replace(/^Bearer /, "");
    const { rows } = await db.query("SELECT user_id FROM sessions WHERE token = $1", [token]);
    if (!rows.length) throw new HttpError(401, "Log in first");
    req.userId = rows[0].user_id;
    next();
  };
}

export function parseId(value) {
  const id = Number(value);
  if (!Number.isInteger(id) || id < 1 || id > 2147483647) throw new HttpError(404, "Not found");
  return id;
}

export function errorHandler(error, _req, res, _next) {
  if (error instanceof z.ZodError) return res.status(400).json({ error: "Invalid input" });
  const status = error.status ?? 500;
  res.status(status).json({ error: status < 500 ? error.message : "Something went wrong" });
}

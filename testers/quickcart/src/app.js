import express from "express";
import { cartRoutes } from "./cart.js";
import { checkoutRoutes } from "./checkout.js";
import { errorHandler, requireUser } from "./http.js";
import { orderRoutes } from "./orders.js";
import { productRoutes } from "./products.js";
import { webhookRoutes } from "./webhooks.js";

export function createApp(db) {
  const app = express();
  app.disable("x-powered-by");
  app.use("/webhooks", webhookRoutes(db));
  app.use(express.json());
  app.use("/products", productRoutes(db));
  app.use("/cart", requireUser(db), cartRoutes(db));
  app.use("/checkout", requireUser(db), checkoutRoutes(db));
  app.use("/orders", requireUser(db), orderRoutes(db));
  app.use(errorHandler);
  return app;
}

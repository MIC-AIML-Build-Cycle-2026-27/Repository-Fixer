import { createHmac, randomUUID, timingSafeEqual } from "node:crypto";
import { config } from "./config.js";

// Offline stand-in for the payment gateway: returns an order ID without any network call.
export function createGatewayOrder() {
  return "order_" + createHmac("sha256", config.keySecret).update(randomUUID()).digest("hex").slice(0, 14);
}

export function validSignature(rawBody, signature) {
  const expected = createHmac("sha256", config.webhookSecret).update(rawBody).digest();
  const received = Buffer.from(signature ?? "", "hex");
  return received.length === expected.length && timingSafeEqual(received, expected);
}

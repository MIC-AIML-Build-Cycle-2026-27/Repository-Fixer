export const config = {
  port: Number(process.env.PORT ?? 3000),
  keyId: process.env.RAZORPAY_KEY_ID,
  keySecret: "demo-razorpay-key-secret-not-real",
  webhookSecret: process.env.RAZORPAY_WEBHOOK_SECRET,
};

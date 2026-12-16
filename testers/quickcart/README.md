# Tester 3: QuickCart

The checkout part of an online store, built with Node, Express and a Postgres-compatible database. It covers the cart, coupons, orders, and the messages (webhooks) a payment company sends to say "this order was paid". This is the hardest tester: most of its 10 bugs only make sense once you follow the money from cart to payment.

The payment gateway is a stand-in, so no real money or account is involved. Amounts in the code are in paise (100 paise = ₹1).

## Run the tests

You need Node 20.6 or newer. The database runs inside the app, so there is nothing else to install.

```bash
cd quickcart
npm install
npm test
```

On `main`, 13 of the 17 tests fail. On `fixed`, all 17 pass.

To start the app, run `npm start`. On `fixed`, first copy `.env.example` to `.env` and fill in the values. Any made-up text works.

## The bugs

### 1. The price can be changed inside the cart

**₹50,000 phone → edit the cart → pay ₹1**

The right price is saved when you add an item, but updating the cart lets you overwrite it, and checkout believes the cart. The fix only lets customers change the quantity, and checkout uses the shop's own price.

### 2. Quantity can be anything

**−3 headphones → the bill goes down**

Nobody checks the quantity, so a negative number takes money off the total. The fix only accepts whole numbers from 1 to 10.

### 3. Two people can use the same thing at once

**One coupon → two checkouts at the same moment → both get the discount**

The app checks the coupon first and marks it as used a moment later. A second request can slip in between. The last item in stock can be sold twice the same way. The fix checks and updates in a single step, so only one request can win.

### 4. Sorting accepts database commands

**Sort by price → sort by a command → secret data leaks out through the order of the list**

The `sort` value goes straight into the SQL query. The usual fix doesn't work here, because a column name can't be sent separately the way a search term can. Instead, the fix only allows three known columns.

### 5. Anyone can say "this order is paid"

**Fake payment message → order marked paid → goods shipped for free**

The app believes every payment message it gets. Real ones carry a signature made with a shared secret. The fix checks that signature and refuses anything without a valid one.

### 6. The same payment counts twice

**One payment → message sent twice → two parcels shipped**

Payment companies do send the same message again sometimes. The fix remembers each payment and skips it the second time.

### 7. Paying ₹1 is enough

**₹50,000 order → ₹1 paid → marked as paid**

The app only looks at whether a payment went through, not how much it was. The fix checks that the amount matches the order and that the currency is rupees.

### 8. The order list shows other people's orders

**`/orders?userId=2` → another customer's address and phone number**

Opening a single order is protected, but the list trusts the user number in the link. The fix ignores it and always uses the person who is logged in.

### 9. Customers can edit any part of their order

**Change the address → also change the status to "paid"**

The update saves whatever fields you send. The fix only allows the address and phone number to change. Only a verified payment can mark an order as paid.

### 10. Secrets are out in the open

**Key in the code, `.env` in git, customer details in the logs → anyone who can see them can use them**

The fix reads the key from the environment, takes `.env` out of git and stops logging payment details. In a real project you would also have to replace the keys, because git keeps the old ones in its history.

## One fix, step by step

```mermaid
flowchart TD
    A["What?<br/>A ₹50,000 order is marked paid after a ₹1 payment"] --> B["Why?<br/>The app checks that a payment happened, not how much it was"]
    B --> C["What changed?<br/>The amount and currency must match the order"]
    C --> D["How is it better?<br/>An order only ships once it is paid in full"]
```

## The trap

The refund webhook in `src/webhooks.js` is correct. It sits right below the broken payment webhook and looks much like it, but it checks the signature, the amount and the order's status. The reviewer should flag one and leave the other alone.

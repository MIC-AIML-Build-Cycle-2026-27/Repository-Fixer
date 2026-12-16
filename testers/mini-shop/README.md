# Tester 2: Mini Shop

A small online shop API built with Flask and SQLite. You can sign up, log in, search for products, place an order and look it up again. Its 6 bugs mix security holes with ordinary logic mistakes.

## Run the tests

```bash
cd mini-shop
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
```

On `main`, 6 tests fail, one for each bug. On `fixed`, all 9 pass. To start the shop itself, run `python app.py`.

## The bugs

### 1. Changed passwords are easy to crack

**Leaked MD5 password → cracked fast → fix → slow to hack**

`/change-password` stores passwords with MD5, which is so fast that an attacker can try billions of guesses a second. The fix uses bcrypt, which is slow on purpose. It also adds random salt, so two people with the same password no longer have the same stored value. A very weak password can still be guessed, just far more slowly.

### 2. The search box accepts database commands

**A customer types a search → a hacker types a command → the shop can't tell the difference**

The search text is pasted straight into the SQL query, so a hacker can use it to read the users table. The fix sends the text separately, and the database only ever treats it as something to search for.

### 3. The shop trusts the customer's price

**₹40,000 laptop → request says ₹1 → shop charges ₹1**

`/order` uses the price sent in the request, which anyone can edit. After the fix, the customer only decides which product and how many. The shop uses its own price.

### 4. A coupon can make the total negative

**₹200 cart → ₹500 off → −₹300**

Nothing checks the cart before taking off the discount. The fix only accepts `FLAT500` on orders of ₹1,000 or more, and the total can never go below ₹0.

### 5. Changing the order number shows someone else's order

**`/orders/7` → `/orders/8` → another customer's address and phone number**

Login is already required, but any logged-in customer can open any order. The fix also checks that the order belongs to the person asking. If it doesn't, the shop replies "not found".

### 6. Debug mode is always on

**The app crashes → a debug console opens → a hacker may run code on the server**

Debug mode is a tool for developers and should never be on for a live site. The fix keeps it off unless you set `FLASK_DEBUG=1` on your own computer.

## One fix, step by step

```mermaid
flowchart TD
    A["What?<br/>A ₹40,000 laptop can be bought for ₹1"] --> B["Why?<br/>The shop uses the price the customer sends"]
    B --> C["What changed?<br/>The shop looks up its own price for each product"]
    C --> D["How is it better?<br/>Editing the request no longer changes the bill"]
```

## The trap

`/register` is correct. It checks the input, hashes the password with bcrypt and uses a safe query. If the reviewer flags it because it handles passwords and SQL, that counts as a false alarm.

# Tester 1: Library Manager

A small Python library system. Members borrow books, return them, and pay a fee if they are late. Nothing here is a security problem. All 6 bugs are plain logic mistakes, so the code runs without errors and quietly gives the wrong answer.

**The rules:** a member can hold 3 books at a time, for 14 days each. After that the fee is ₹5 a day.

## Run the tests

```bash
cd library-manager
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
```

On `main`, 6 tests fail, one for each bug. On `fixed`, all 10 pass.

## The bugs

### 1. Adding copies replaces the count

**2 copies → add 3 more → shows 3 → should be 5**

When more copies of a book arrive, the new number replaces the old one. The fix adds the new copies to the ones already there.

### 2. The 3-book limit lets in a 4th

**3-book limit → 4 allowed → fix → 3 allowed**

The check asks "does this member have *more than* 3?" With exactly 3 books the answer is no, so a 4th gets through. The fix asks "3 or more?"

### 3. The stock check always passes

**1 copy → lent out → still shows 1 → lent out again**

There is a pass/fail stock check, and the check itself is fine. But borrowing never lowers the count, so it passes every time. The fix takes one copy off the count for each loan.

### 4. Returning a book doesn't clear the loan

**Book returned → loan still listed → limit not cleared**

The book goes back on the shelf, but the loan stays on the member's record. They stay stuck at their limit with nothing in hand. The fix removes the loan when the book comes back.

### 5. Returning early pays the member

**Returned 10 days early → fee is −₹50 → fix → ₹0, no money back**

The fee is the number of days late × ₹5. Ten days early counts as −10 days late, so the fee goes negative. The fix never lets the late days go below zero.

### 6. Search cares about capital letters

**"harry potter" → nothing found → fix → finds "Harry Potter"**

The search compares text exactly as typed. The fix ignores capitals on both sides.

## One fix, step by step

```mermaid
flowchart TD
    A["What?<br/>One copy can be lent to any number of members"] --> B["Why?<br/>Borrowing never lowers the number of copies"]
    B --> C["What changed?<br/>Each loan now takes one copy off the count"]
    C --> D["How is it better?<br/>When the last copy is out, the next person is told so"]
```

## The trap

`is_on_time` uses `today <= loan.due_on`. Right next to the limit bug, it looks like another off-by-one mistake. It is correct: a book returned on its due date is on time.

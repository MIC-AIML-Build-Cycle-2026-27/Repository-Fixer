# Testers (FINAL)

Three small apps with bugs planted on purpose. We use them to check how well our AI code reviewer **finds** problems and, once the fixing stage is built, how well it **fixes** them.

> These apps are insecure by design. Run them on your own computer only, and never put them online. Every key in here is fake.

| Tester | What it is | Planted bugs | What it checks |
|---|---|---|---|
| 1. [Library Manager](library-manager) | Python library system | 6 | Logic mistakes: the code runs, but the answer is wrong |
| 2. [Mini Shop](mini-shop) | Flask shop API | 6 | Security and logic mixed together |
| 3. [QuickCart](quickcart) | Node checkout service | 10 | Payment rules that span several steps and files |

They get harder as you go. Each one also has a **trap**: code that looks suspicious but is correct. A good reviewer leaves it alone.

## How we explain a fix

Saying "fixed" isn't enough. For every bug we want to answer four questions, in this order:

```mermaid
flowchart TD
    A["What?<br/>What is going wrong"] --> B["Why?<br/>What in the code causes it"]
    B --> C["What changed?<br/>The fix"]
    C --> D["How is it better?<br/>What can no longer happen"]
```

Each tester's README walks through one of its bugs this way. The plan is to show the same flow in our frontend next to each fix.

## The buggy and fixed versions

This folder holds the **buggy** version. Some tests fail here, and that is expected.

The fixed version is in the separate [testers repo](https://github.com/Anshuuu0635/testers), which has two branches:

- **`main`** has the bugs, the same as this folder.
- **`fixed`** has every bug solved. All tests pass.

When a README here mentions `main` or `fixed`, it means those two branches. To see exactly what changed, [compare them](https://github.com/Anshuuu0635/testers/compare/main...fixed).

| Tester | Tests failing on `main` | Tests failing on `fixed` |
|---|---|---|
| Library Manager | 6 of 10 | 0 |
| Mini Shop | 6 of 9 | 0 |
| QuickCart | 13 of 17 | 0 |

QuickCart has more failing tests than bugs because two of its bugs need more than one test.

## Scoring the reviewer

| | Library Manager | Mini Shop | QuickCart |
|---|---|---|---|
| Bugs found | /6 | /6 | /10 |
| Correct code wrongly flagged | | | |
| Failing tests that pass after its fixes | /6 | /6 | /13 |
| Most serious bugs listed first? | | | |

To keep the score fair:

- Give the reviewer only the code. The READMEs and tests give the answers away.
- Don't train the model on these apps, or it is only remembering the answers.

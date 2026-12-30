# Home budget agent

Course project by three students with no programming background. One AI agent
closes the month for a household: it merges bank, credit card, Bit and document
records, categorizes them, finds duplicates and anomalies, and sums up income
and expenses for the month and the year.

Explain what you do in simple Hebrew, addressing them in feminine plural.

## Rules

- Python and Streamlit. The interface is in Hebrew, right to left.
- Made-up data only. The repository is public: never add real personal data.
- One agent with exactly four tools: list transactions, find issues, summarize, save.
- Every calculation happens in code, never in the model. Screens and tools share
  the functions in `budget/figures.py`, so their numbers always match.
- Nothing is saved until the user clicks "אשר".
- The model is reached through a free API. Provider, model names and key come
  from the environment (`.env.example`), never from code. Never commit `.env`.
- The user never sees a traceback. Raise `AgentError` with a clear Hebrew message.
- Work on a separate branch and open a Pull Request that says what changed and
  why. Never commit to `main` and never merge: a groupmate reviews and merges.
- Write commit messages that say what changed, not "update" or "fix".

## Columns and categories

`budget/schema.py` is the source of truth and `docs/data-contract.md` explains
it. All three students rely on these names. Change both files together, and only
after the group agreed.

## Screens

Exactly three: expenses, income, dashboard. Numbers and charts only, with no
written conclusions, no transaction ids and nothing the user does not need. Everything about the
agent lives in the collapsible side panel (`ui/agent_panel.py`).

## Connection points

- `budget/transactions.py` reads the files in `data/`. The screens and the tools
  both start from `load_transactions()`.
- `budget/review.py` finds what waits for the user and applies what she approved.
  `budget/issues.py` holds the rest of the checks.
- `budget/saved.py`: `commit()` is the only function that writes, to `saved/`.
  Only a click on "אשר" may call it, never the model.
- `tools/__init__.py`: the agent sends `schemas()` to the model and calls
  `run_tool()`. A result with a `change` must wait for "אשר" and then `commit()`.
- Tool results are shown to the user, so they never contain transaction ids.
- `agent/runner.py`: the panel calls `ask()`. Keep its signature and return type.
  The model's instructions are in `agent/prompt.py`. Tests use a fake provider,
  never a real key.

## Commands

- Run: `streamlit run app.py`
- Test: `pytest` (after `pip install -r requirements-dev.txt`)

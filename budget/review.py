"""Transactions that wait for the user, and what she decided about them.

Nothing here writes to a file. budget/saved.py does, after "אשר".
"""

import pandas as pd

from budget.schema import (
    CASH_FLOW,
    CATEGORY_BY_NAME,
    EXPENSE,
    INTERNAL_TRANSFER,
    NON_CASH_FLOW,
    ONE_OFF_THRESHOLD,
    STATUS_APPROVED,
)  # fmt: skip
from budget.transactions import with_values

# Transaction id -> the columns the user approved for it.
Decisions = dict[str, dict[str, str]]

# Marks a transaction that the user removed because it was charged twice. The
# files in data/ keep it. It only leaves the table the screens and tools use.
REMOVED = {"removed": "כן"}

# This many big payments to the same place in a year are regular, like rent.
# Small ones do not count: many small purchases in a clothes shop do not make
# one very big purchase there regular.
_REGULAR_FROM = 3

# A word in the description -> the category to offer first. The user can choose
# another one, and nothing changes before she clicks "אשר".
_HINTS = {
    "ספרים": ("לימודים", "ציוד לימודי"),
    "מספרת": ("ביגוד וטיפוח", "תספורת"),
    "פיצה": ("אוכל בחוץ", "אוכל בדרכים"),
    "חניון": ("דלק ותחבורה", "חניות"),
    "צעצועים": ("פנאי", "מתנות לאחרים"),
}


def suggest_category(description: str) -> tuple[str, str] | None:
    return next((pair for word, pair in _HINTS.items() if word in description), None)


def waiting_for_review(
    transactions: pd.DataFrame, year: int, month: int | None
) -> pd.DataFrame:
    """Rows without a category, and big one-off expenses counted as regular."""
    rows = transactions[transactions["year"] == year]
    big = (rows["direction"] == EXPENSE) & (rows["value"] > ONE_OFF_THRESHOLD)
    times = big.groupby(rows["description"]).transform("sum")
    one_off = big & (rows["kind"] == CASH_FLOW) & (times < _REGULAR_FROM)
    waiting = ((rows["category"] == "") | one_off) & (rows["status"] != STATUS_APPROVED)
    if month is not None:
        waiting &= rows["month"] == month
    return rows[waiting]


def choose_category(category: str, subcategory: str) -> dict[str, str]:
    """The decision to put a transaction in this category."""
    return {
        "category": category,
        "subcategory": subcategory,
        "kind": "" if category == INTERNAL_TRANSFER else CATEGORY_BY_NAME[category].kind,
        "status": STATUS_APPROVED,
    }


def choose_kind(one_off: bool) -> dict[str, str]:
    """The answer to "is this a one-off expense?"."""
    return {"kind": NON_CASH_FLOW if one_off else CASH_FLOW, "status": STATUS_APPROVED}


def apply_decisions(transactions: pd.DataFrame, decisions: Decisions) -> pd.DataFrame:
    """A new table with the approved values. The given table does not change."""
    if not decisions:
        return transactions
    removed = [id_ for id_, values in decisions.items() if values == REMOVED]
    rows = transactions[~transactions["id"].isin(removed)].reset_index(drop=True)
    for transaction_id, values in decisions.items():
        if values == REMOVED:
            continue
        rows.loc[rows["id"] == transaction_id, list(values)] = list(values.values())
    return with_values(rows)

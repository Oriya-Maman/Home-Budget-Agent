"""Transactions that wait for the user, and what she decided about them.

Decisions are kept by the caller (today: the browser session). Nothing here
writes to a file. The save tool will do that.
"""

import pandas as pd

from budget.schema import (
    CASH_FLOW,
    CATEGORY_BY_NAME,
    EXPENSE,
    NON_CASH_FLOW,
    ONE_OFF_THRESHOLD,
    STATUS_APPROVED,
)  # fmt: skip
from budget.transactions import with_values

# Transaction id -> the columns the user approved for it.
Decisions = dict[str, dict[str, str]]

# A description seen this many times in a year is a regular payment, like rent.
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
    times = rows.groupby("description")["description"].transform("size")
    one_off = (
        (rows["direction"] == EXPENSE)
        & (rows["kind"] == CASH_FLOW)
        & (rows["value"] > ONE_OFF_THRESHOLD)
        & (times < _REGULAR_FROM)
    )
    waiting = ((rows["category"] == "") | one_off) & (rows["status"] != STATUS_APPROVED)
    if month is not None:
        waiting &= rows["month"] == month
    return rows[waiting]


def choose_category(category: str, subcategory: str) -> dict[str, str]:
    """The decision to put a transaction in this category."""
    return {
        "category": category,
        "subcategory": subcategory,
        "kind": CATEGORY_BY_NAME[category].kind,
        "status": STATUS_APPROVED,
    }


def choose_kind(one_off: bool) -> dict[str, str]:
    """The answer to "is this a one-off expense?"."""
    return {"kind": NON_CASH_FLOW if one_off else CASH_FLOW, "status": STATUS_APPROVED}


def apply_decisions(transactions: pd.DataFrame, decisions: Decisions) -> pd.DataFrame:
    """A new table with the approved values. The given table does not change."""
    if not decisions:
        return transactions
    rows = transactions.copy()
    for transaction_id, values in decisions.items():
        rows.loc[rows["id"] == transaction_id, list(values)] = list(values.values())
    return with_values(rows)

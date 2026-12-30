"""Finds what looks wrong in the transactions. Rules only, no model.

Never reads data/planted_cases.csv: that is the answer key, for tests only.
"""

import re
from dataclasses import dataclass
from datetime import date

import pandas as pd

from budget.review import suggest_category, waiting_for_review
from budget.schema import EXPENSE
from ui.format import shekels

UNCATEGORIZED = "ממתין לסיווג"
DUPLICATE = "חיוב כפול"
UNUSUAL = "סכום חריג"
ONE_OFF = "הוצאה גדולה חד-פעמית"
MISSING = "תשלום חסר"
MISMATCH = "מסמך לא תואם לבנק"
ISSUE_TYPES = (UNCATEGORIZED, DUPLICATE, UNUSUAL, ONE_OFF, MISSING, MISMATCH)

# A monthly bill is unusual when it is more than twice the usual one, and the
# difference is worth asking about.
_UNUSUAL_TIMES = 2
_UNUSUAL_DIFFERENCE = 100
_ENOUGH_TO_COMPARE = 3

_SAME = ["source", "date", "description", "amount"]


@dataclass(frozen=True)
class Issue:
    type: str
    row_id: str  # a transaction or a document. Never shown.
    date: date
    description: str
    amount: float
    explanation: str
    question: str

    @property
    def key(self) -> str:
        return f"{self.type}:{self.row_id}"


def _issue(type_: str, row, explanation: str, question: str) -> Issue:
    return Issue(
        type_, row.id, row.date.date(), row.description, float(row.amount), explanation, question
    )


def _waiting(rows: pd.DataFrame, year: int) -> list[Issue]:
    found = []
    for row in waiting_for_review(rows, year, None).itertuples():
        if row.category:
            found.append(_issue(
                ONE_OFF, row, f"מעל 1,000 ש״ח, ונרשמה כהוצאה שוטפת ({row.category})",
                "זו הוצאה חד-פעמית?",
            ))  # fmt: skip
            continue
        hint = suggest_category(row.description)
        found.append(_issue(
            UNCATEGORIZED, row, "אין קטגוריה, ולכן היא לא נספרת",
            f"לסווג כ{hint[0]}, {hint[1]}?" if hint else "על מה זה היה?",
        ))  # fmt: skip
    return found


def _duplicates(rows: pd.DataFrame) -> list[Issue]:
    again = rows[rows.duplicated(_SAME)]
    return [
        _issue(DUPLICATE, row, "אותו מקום, אותו יום ואותו סכום יותר מפעם אחת", "למחוק את החיוב המיותר?")
        for row in again.itertuples()
    ]


def _unusual(rows: pd.DataFrame) -> list[Issue]:
    """Only payments that come at most once a month: other amounts vary anyway."""
    found = []
    expenses = rows[(rows["direction"] == EXPENSE) & (rows["value"] > 0)].drop_duplicates(_SAME)
    for _, bills in expenses.groupby("description"):
        if bills["month"].duplicated().any() or len(bills) <= _ENOUGH_TO_COMPARE:
            continue
        for row in bills.itertuples():
            others = bills.loc[bills.index != row.Index, "value"]
            usual = others.median()
            if row.value > usual * _UNUSUAL_TIMES and row.value - usual >= _UNUSUAL_DIFFERENCE:
                low, high = shekels(others.min()), shekels(others.max())
                found.append(_issue(
                    UNUSUAL, row, f"בשאר החודשים התשלום היה בין {low} ל-{high}", "הסכום נכון?"
                ))  # fmt: skip
    return found


def _expected_payments(document) -> list[tuple[str, str, float]]:
    """(column, value to look for in it, amount) for each payment in a document."""
    if document.doc_type == "תלוש שכר":
        return [("category", "משכורת", float(document.amount))]
    parts = (re.fullmatch(r"(.+) ([\d.]+)", part.strip()) for part in document.details.split(";"))
    return [("subcategory", part[1], -float(part[2])) for part in parts if part]


def _documents(rows: pd.DataFrame, documents: pd.DataFrame) -> list[Issue]:
    found = []
    for document in documents.itertuples():
        for column, name, amount in _expected_payments(document):
            paid = rows.loc[
                (rows["month"] == document.month)
                & (rows["owner"] == document.owner)
                & (rows[column] == name),
                "amount",
            ]
            if ((paid - amount).abs() < 0.01).any():
                continue
            row = document._replace(amount=amount)
            if paid.empty:
                type_, question = MISSING, "התשלום עבר בדרך אחרת, או שהוא באמת חסר?"
                explanation = f"יש {document.doc_type} על {shekels(abs(amount), True)}, אבל אין תנועה מתאימה"
            else:
                type_, question = MISMATCH, "לבדוק מה גרם להפרש?"
                actual = abs(paid.sum())
                gap = shekels(abs(abs(amount) - actual), True)
                explanation = (
                    f"ב{document.doc_type} {shekels(abs(amount), True)}, "
                    f"ובתנועות {shekels(actual, True)}. הפרש של {gap}"
                )
            found.append(Issue(
                type_, f"{row.id}-{name}", row.date.date(), f"{document.doc_type}: {name}",
                amount, explanation, question,
            ))  # fmt: skip
    return found


def find_issues(
    transactions: pd.DataFrame,
    documents: pd.DataFrame,
    year: int,
    month: int | None = None,
    dismissed: tuple[str, ...] = (),
) -> list[Issue]:
    """Open issues, oldest first. Each month is compared with its whole year."""
    rows = transactions[transactions["year"] == year]
    found = [
        *_waiting(rows, year),
        *_duplicates(rows),
        *_unusual(rows),
        *_documents(rows, documents[documents["year"] == year]),
    ]
    return sorted(
        (
            issue
            for issue in found
            if issue.key not in dismissed and month in (None, issue.date.month)
        ),
        key=lambda issue: (issue.date, ISSUE_TYPES.index(issue.type)),
    )

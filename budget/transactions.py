"""Reads the files in data/ and turns them into the table the figures need."""

from pathlib import Path

import pandas as pd

from budget.schema import CATEGORY_BY_NAME, INCOME, INTERNAL_TRANSFER

DATA = Path(__file__).parents[1] / "data"
FILES = ("bank.csv", "credit.csv", "bit.csv")


def load_transactions() -> pd.DataFrame:
    """Every transaction from the three sources, oldest first.

    Adds year, month, direction, and value: the amount counted in the totals.
    A refund has a negative value, because it makes the expense smaller.
    """
    rows = pd.concat(
        [pd.read_csv(DATA / name, encoding="utf-8-sig", parse_dates=["date"]) for name in FILES],
        ignore_index=True,
    )
    text = ["category", "subcategory", "kind", "note"]
    rows[text] = rows[text].fillna("").astype(str)
    rows["year"], rows["month"] = rows["date"].dt.year, rows["date"].dt.month
    rows = rows.sort_values(["date", "id"], kind="stable").reset_index(drop=True)
    return with_values(rows)


def load_documents() -> pd.DataFrame:
    """Payslips and rent bills. They are compared with the bank, never counted."""
    rows = pd.read_csv(DATA / "documents.csv", encoding="utf-8-sig", parse_dates=["date"])
    rows["details"] = rows["details"].fillna("").astype(str)
    return rows.assign(year=rows["date"].dt.year, month=rows["date"].dt.month)


def with_values(rows: pd.DataFrame) -> pd.DataFrame:
    """Fill direction and value from the category. Call again after it changes."""
    direction = [
        CATEGORY_BY_NAME[name].direction if name in CATEGORY_BY_NAME else ""
        for name in rows["category"]
    ]
    value = rows["amount"].where(pd.Series(direction, index=rows.index) == INCOME, -rows["amount"])
    return rows.assign(direction=direction, value=value)


def counted(transactions: pd.DataFrame) -> pd.DataFrame:
    """Without internal transfers and without rows that have no category yet."""
    return transactions[~transactions["category"].isin(["", INTERNAL_TRANSFER])]


def monthly_totals(transactions: pd.DataFrame) -> pd.DataFrame:
    """One row per month, category, sub-category, kind and owner."""
    keys = ["year", "month", "category", "subcategory", "direction", "kind", "owner"]
    totals = counted(transactions).groupby(keys, as_index=False)["value"].sum()
    return totals.rename(columns={"value": "amount"})

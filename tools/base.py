"""What the four tools share: the data they read, their result, input checks."""

from dataclasses import dataclass
from typing import Any

import pandas as pd

from budget.review import apply_decisions
from budget.saved import Change, Saved, load_saved
from budget.schema import TRANSACTION_COLUMNS
from budget.transactions import load_documents, load_transactions, monthly_totals
from ui.format import MONTHS


class ToolError(Exception):
    """A request the tool cannot do. The Hebrew message says what to fix."""


@dataclass(frozen=True)
class BudgetData:
    transactions: pd.DataFrame  # with everything the user approved
    documents: pd.DataFrame
    saved: Saved

    @property
    def totals(self) -> pd.DataFrame:
        return monthly_totals(self.transactions)


@dataclass(frozen=True)
class ToolResult:
    """data goes to the model and to "הצעדים של הסוכן", so it has no ids.
    table is for the screen. change waits for a click on "אשר"."""

    data: dict[str, Any]
    table: pd.DataFrame | None = None
    change: Change | None = None


def load_data() -> BudgetData:
    saved = load_saved()
    transactions = apply_decisions(load_transactions(), saved.decisions)
    return BudgetData(transactions, load_documents(), saved)


def money(amount: float) -> float:
    return round(float(amount), 2)


def one_of(value: str | None, options: tuple[str, ...], what: str) -> str | None:
    if value in (None, ""):
        return None
    if value not in options:
        raise ToolError(f"אין {what} בשם \"{value}\". האפשרויות: {', '.join(options)}")
    return value


def period(data: BudgetData, year: int | None, month: int | None) -> tuple[int, int | None, str]:
    """The year (by default the latest one), the month, and their Hebrew name."""
    years = sorted(int(y) for y in data.transactions["year"].unique())
    year = years[-1] if year is None else whole_number(year, "שנה")
    if year not in years:
        raise ToolError(f"אין נתונים לשנת {year}. יש נתונים לשנים: {', '.join(map(str, years))}")
    if month is None:
        return year, None, f"שנת {year}"
    month = whole_number(month, "חודש")
    if not 1 <= month <= 12:
        raise ToolError("חודש הוא מספר בין 1 ל-12")
    rows = data.transactions
    if not ((rows["year"] == year) & (rows["month"] == month)).any():
        raise ToolError(f"אין נתונים ל{MONTHS[month - 1]} {year}")
    return year, month, f"{MONTHS[month - 1]} {year}"


def whole_number(value: Any, what: str) -> int:
    number = decimal_number(value, what)
    if number != int(number):
        raise ToolError(f"{what}: צריך מספר שלם")
    return int(number)


def decimal_number(value: Any, what: str) -> float:
    """Models sometimes send a number as text."""
    try:
        number = float(str(value).replace(",", "").replace("₪", ""))
        if abs(number) == float("inf") or number != number:
            raise ValueError
        return number
    except ValueError:
        raise ToolError(f"{what}: צריך מספר, והתקבל \"{value}\"") from None


SHOWN = ("date", "description", "amount", "source", "category", "subcategory", "kind", "owner", "status")


def readable(rows: pd.DataFrame) -> pd.DataFrame:
    """The columns a person needs, with Hebrew names and without ids."""
    shown = rows[list(SHOWN)].assign(date=rows["date"].dt.strftime("%Y-%m-%d"))
    return shown.rename(columns=TRANSACTION_COLUMNS).reset_index(drop=True)

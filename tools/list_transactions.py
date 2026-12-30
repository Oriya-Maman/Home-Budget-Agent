"""Tool 1: show transactions."""

import pandas as pd

from budget.schema import (
    CATEGORY_NAMES, DOCUMENT_COLUMNS, EXPENSE, INCOME, KINDS, OWNERS, SOURCES, CATEGORIES,
)  # fmt: skip
from budget.transactions import counted
from tools.base import (
    BudgetData, ToolError, ToolResult, decimal_number, money, one_of, period, readable, whole_number,
)  # fmt: skip

DOCUMENTS = SOURCES[-1]
SUBCATEGORIES = tuple(dict.fromkeys(name for c in CATEGORIES for name in c.subcategories))
NEWEST, LARGEST = "תאריך", "סכום"
MOST_ROWS = 50


def _category(name: str | None) -> str | None:
    inside = [c.name for c in CATEGORIES if name in c.subcategories]
    if inside and name not in CATEGORY_NAMES:
        raise ToolError(f"\"{name}\" הוא פירוט בתוך {' או '.join(inside)}. צריך לשלוח אותו ב-subcategory")
    return one_of(name, CATEGORY_NAMES, "קטגוריה")


def _documents(rows: pd.DataFrame, name: str) -> ToolResult:
    columns = [column for column in DOCUMENT_COLUMNS if column != "id"]
    table = rows[columns].assign(date=rows["date"].dt.strftime("%Y-%m-%d"))
    table = table.rename(columns=DOCUMENT_COLUMNS).reset_index(drop=True)
    data = {
        "תקופה": name,
        "מספר מסמכים": len(table),
        "הערה": "מסמכים משמשים להשוואה בלבד ולא נספרים בסכומים",
        "מסמכים": table.to_dict("records"),
    }
    return ToolResult(data, table)


def list_transactions(
    data: BudgetData,
    year: int | None = None,
    month: int | None = None,
    direction: str | None = None,
    category: str | None = None,
    subcategory: str | None = None,
    source: str | None = None,
    kind: str | None = None,
    owner: str | None = None,
    text: str | None = None,
    min_amount: float | None = None,
    sort: str | None = None,
    limit: int | None = None,
) -> ToolResult:
    """Transactions that match every filter given, and their exact totals.

    The totals cover all the matches, even when only some rows are returned.
    """
    year, month, name = period(data, year, month)
    source = one_of(source, SOURCES, "מקור")
    owner = one_of(owner, OWNERS, "שייך ל")
    filters = {
        "direction": one_of(direction, (INCOME, EXPENSE), "כיוון"),
        "category": _category(category),
        "subcategory": one_of(subcategory, SUBCATEGORIES, "פירוט"),
        "kind": one_of(kind, KINDS, "סוג"),
    }
    sort = one_of(sort, (NEWEST, LARGEST), "מיון") or NEWEST
    limit = 20 if limit is None else min(max(whole_number(limit, "כמות"), 1), MOST_ROWS)
    smallest = None if min_amount is None else decimal_number(min_amount, "סכום")

    rows = data.documents if source == DOCUMENTS else data.transactions
    rows = rows[rows["year"] == year]
    if month is not None:
        rows = rows[rows["month"] == month]
    if owner:
        rows = rows[rows["owner"] == owner]
    if smallest is not None:
        rows = rows[rows["amount"].abs() >= smallest]
    if source == DOCUMENTS:
        if any(filters.values()):
            raise ToolError("למסמכים אין קטגוריה או סוג. אפשר לסנן אותם לפי חודש, שייך ל, סכום וטקסט")
        if text:
            inside = rows["doc_type"] + " " + rows["issuer"] + " " + rows["details"]
            rows = rows[inside.str.contains(str(text), case=False, regex=False)]
        return _documents(rows, name)

    if source:
        rows = rows[rows["source"] == source]
    for column, value in filters.items():
        if value:
            rows = rows[rows[column] == value]
    if text:
        rows = rows[rows["description"].str.contains(str(text), case=False, regex=False)]

    if sort == LARGEST:
        rows = rows.sort_values("amount", key=abs, ascending=False, kind="stable")
    in_totals = counted(rows)
    table = readable(rows)
    result = {
        "תקופה": name,
        "מספר תנועות": len(rows),
        "סך הכנסות": money(in_totals.loc[in_totals["direction"] == INCOME, "value"].sum()),
        "סך הוצאות": money(in_totals.loc[in_totals["direction"] == EXPENSE, "value"].sum()),
        "תנועות שלא נספרות בסכומים": len(rows) - len(in_totals),
        "תנועות": table.head(limit).to_dict("records"),
    }
    if len(rows) > limit:
        result["הערה"] = f"מוצגות {limit} מתוך {len(rows)}. הסכומים הם של כולן"
    return ToolResult(result, table)

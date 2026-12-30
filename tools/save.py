"""Tool 4: prepare a change to save.

The tool itself writes nothing, so the model cannot save on its own. It
returns a change, and only the "אשר" button passes it to budget.saved.commit().
"""

from datetime import date as Date

import pandas as pd

from budget import figures, issues
from budget.review import REMOVED, apply_decisions, choose_category, choose_kind
from budget.saved import Change, month_key
from budget.schema import (
    CATEGORIES, CATEGORY_BY_NAME, CATEGORY_NAMES, INCOME, INTERNAL_TRANSFER, KINDS, LARGE_GROCERIES,
    LARGE_GROCERIES_FROM, NON_CASH_FLOW, SMALL_GROCERIES,
)  # fmt: skip
from budget.transactions import monthly_totals
from tools.base import BudgetData, ToolError, ToolResult, decimal_number, money, one_of, period
from ui.format import shekels

SET_CATEGORY = "קביעת קטגוריה"
SET_KIND = "קביעת סוג"
REMOVE_DUPLICATE = "מחיקת חיוב כפול"
MARK_FINE = "סימון כתקין"
CLOSE_MONTH = "סגירת חודש"
ACTIONS = (SET_CATEGORY, SET_KIND, REMOVE_DUPLICATE, MARK_FINE, CLOSE_MONTH)

_WAITS = "עוד לא נשמר. מחכה ללחיצה על \"אשר\""


def _day(value: str | None) -> Date:
    try:
        return Date.fromisoformat(str(value))
    except ValueError:
        raise ToolError("צריך תאריך בצורה 2026-03-15") from None


def _the_one(matches: list, description: str | None, what: str):
    """The only match. Rows that look exactly the same count as one."""
    if description and len(matches) > 1:
        matches = [m for m in matches if description.strip() in m.description] or matches
    if not matches:
        raise ToolError(f"לא נמצאה {what} בתאריך ובסכום האלה")
    if len({(m.description, m.amount) for m in matches}) > 1:
        names = ", ".join(dict.fromkeys(m.description for m in matches))
        raise ToolError(f"יש כמה אפשרויות: {names}. צריך לשלוח גם תיאור")
    return matches[-1]


def _transaction(data: BudgetData, day: Date, amount: float, description: str | None):
    rows = data.transactions
    same = (rows["date"].dt.date == day) & ((rows["amount"].abs() - amount).abs() < 0.01)
    return _the_one(list(rows[same].itertuples()), description, "תנועה")


def _pick_category(row, category: str | None, subcategory: str | None) -> dict[str, str]:
    # "ציוד לימודי" alone is enough, because only one category has it.
    if category not in CATEGORY_NAMES:
        part = category or subcategory
        inside = [c.name for c in CATEGORIES if part in c.subcategories]
        if len(inside) == 1:
            category, subcategory = inside[0], part
    name = one_of(category, CATEGORY_NAMES, "קטגוריה")
    if name is None:
        raise ToolError("צריך לבחור קטגוריה")
    if name == INTERNAL_TRANSFER:
        return choose_category(name, "")
    known = CATEGORY_BY_NAME[name]
    if known.direction == INCOME and row.amount < 0:
        raise ToolError(f"{name} היא קטגוריה של הכנסות, והתנועה הזו היא הוצאה")
    if name == "סופר":  # the size decides, by the group's rule
        large = abs(row.amount) >= LARGE_GROCERIES_FROM
        return choose_category(name, LARGE_GROCERIES if large else SMALL_GROCERIES)
    part = one_of(subcategory, known.subcategories, f"פירוט של {name}") if known.subcategories else ""
    if part is None:
        raise ToolError(f"צריך לבחור פירוט של {name}: {', '.join(known.subcategories)}")
    return choose_category(name, part)


def _named(row) -> str:
    return f"{row.description}, {row.date.day}.{row.date.month}, {shekels(abs(row.amount), True)}"


def _describe(values: dict[str, str]) -> str:
    return ", ".join(filter(None, (values["category"], values["subcategory"], values["kind"])))


def _proposal(
    data: BudgetData, row, decision: dict[str, str], text: str, before: str, after: str
) -> ToolResult:
    """Also says what the change does to that month's balance."""
    year, month = int(row.year), int(row.month)
    changed = apply_decisions(data.transactions, {row.id: decision})
    old = figures.left_for_savings(data.totals, year, month).total
    new = figures.left_for_savings(monthly_totals(changed), year, month).total
    key = month_key(year, month)
    result = {
        "מצב": _WAITS,
        "הצעה": text,
        "לפני": before,
        "אחרי": after,
        "יתרה חודשית לפני": money(old),
        "יתרה חודשית אחרי": money(new),
    }
    if key in data.saved.closed_months:
        result["הערה"] = "החודש הזה כבר נסגר. השינוי יפתח אותו מחדש"
    return ToolResult(
        result,
        pd.DataFrame({"": ["לפני", "אחרי"], "תנועה": [before, after], "יתרה חודשית": [money(old), money(new)]}),
        Change(decisions={row.id: decision}, reopens=key),
    )


def _close(data: BudgetData, year: int | None, month: int | None) -> ToolResult:
    if month is None:
        raise ToolError("איזה חודש לסגור?")
    year, month, name = period(data, year, month)
    key = month_key(year, month)
    if key in data.saved.closed_months:
        raise ToolError(f"{name} כבר נסגר")
    found = issues.find_issues(
        data.transactions, data.documents, year, month, data.saved.dismissed
    )
    waiting = sum(issue.type == issues.UNCATEGORIZED for issue in found)
    if waiting:
        raise ToolError(f"אי אפשר לסגור את {name}. תנועות בלי קטגוריה: {waiting}")
    result = {
        "מצב": _WAITS,
        "הצעה": f"לסגור את {name}",
        "יתרה חודשית": money(figures.left_for_savings(data.totals, year, month).total),
        "בעיות שעוד פתוחות": len(found),
    }
    return ToolResult(result, change=Change(closes=key))


def _mark_fine(data: BudgetData, day: Date, amount: float, description: str | None) -> ToolResult:
    found = issues.find_issues(
        data.transactions, data.documents, day.year, day.month, data.saved.dismissed
    )
    issue = _the_one(
        [i for i in found if i.date == day and abs(abs(i.amount) - amount) < 0.01],
        description, "בעיה פתוחה",
    )  # fmt: skip
    if issue.type == issues.UNCATEGORIZED:
        raise ToolError("לתנועה הזו אין קטגוריה. צריך לבחור לה קטגוריה")
    text = f"לסמן כתקין: {issue.type}, {_named(issue)}"
    # The answer to "is it one-off?" is kept on the transaction, like in the panel.
    if issue.type == issues.ONE_OFF:
        row = _transaction(data, day, amount, issue.description)
        return ToolResult(
            {"מצב": _WAITS, "הצעה": text},
            change=Change(decisions={row.id: choose_kind(one_off=False)}),
        )
    return ToolResult({"מצב": _WAITS, "הצעה": text}, change=Change(dismissed=issue.key))


def save(
    data: BudgetData,
    action: str | None = None,
    date: str | None = None,
    amount: float | None = None,
    description: str | None = None,
    category: str | None = None,
    subcategory: str | None = None,
    kind: str | None = None,
    year: int | None = None,
    month: int | None = None,
) -> ToolResult:
    """Prepare one change. A transaction is named by its date and amount."""
    action = one_of(action, ACTIONS, "פעולה")
    if action is None:
        raise ToolError(f"צריך לבחור פעולה: {', '.join(ACTIONS)}")
    if action == CLOSE_MONTH:
        return _close(data, year, month)
    day, amount = _day(date), abs(decimal_number(amount, "סכום"))
    if action == MARK_FINE:
        return _mark_fine(data, day, amount, description)

    row = _transaction(data, day, amount, description)
    before = _describe(row._asdict()) or "בלי קטגוריה"
    if action == SET_CATEGORY:
        decision = _pick_category(row, category, subcategory)
        after = _describe(decision)
        chosen = ", ".join(filter(None, (decision["category"], decision["subcategory"])))
        text = f"לסווג כ{chosen}: {_named(row)}"
        return _proposal(data, row, decision, text, before, after)
    if action == SET_KIND:
        kind = one_of(kind, KINDS, "סוג")
        if kind is None or row.category in ("", INTERNAL_TRANSFER):
            raise ToolError("צריך לבחור סוג, שוטף או חד-פעמי, לתנועה שכבר יש לה קטגוריה")
        decision = choose_kind(one_off=kind == NON_CASH_FLOW)
        # An earlier approved category must stay when only the kind changes.
        decision = data.saved.decisions.get(row.id, {}) | decision
        after = _describe(row._asdict() | decision)
        return _proposal(data, row, decision, f"לשנות ל{kind}: {_named(row)}", before, after)

    twins = data.transactions[data.transactions["date"].dt.date == day]
    twins = twins[(twins["description"] == row.description) & (twins["amount"] == row.amount)]
    if len(twins[twins["source"] == row.source]) < 2:
        raise ToolError("התנועה הזו מופיעה פעם אחת בלבד, ולכן היא לא חיוב כפול")
    return _proposal(data, row, REMOVED, f"למחוק חיוב כפול: {_named(row)}", "נספר פעמיים", "נספר פעם אחת")

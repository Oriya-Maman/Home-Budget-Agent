"""What the agent did, in words: which tool, what it was asked, what came back."""

from datetime import date
from html import escape
from typing import Any

from agent.runner import Step
from budget.schema import INCOME
from ui.format import MONTHS, money

# How each tool argument is called on the screen.
_ARGUMENTS = {
    "year": "שנה", "month": "חודש", "direction": "כיוון", "category": "קטגוריה",
    "subcategory": "פירוט", "source": "מקור", "kind": "סוג", "owner": "שייך ל",
    "text": "מילה בתיאור", "min_amount": "מסכום", "sort": "סדר לפי", "limit": "עד כמה תנועות",
    "type": "סוג בעיה", "action": "פעולה", "date": "תאריך", "amount": "סכום",
    "description": "תיאור",
}  # fmt: skip
_AMOUNTS = ("amount", "min_amount")
_MOST_FACTS = 5
_MOST_ROWS = 3


def _day(text: str) -> str:
    try:
        day = date.fromisoformat(text)
    except ValueError:
        return escape(text)
    return f'<span class="num">{day.day}.{day.month}</span>'


def _argument(name: str, value: Any) -> str:
    if name == "month" and str(value).isdigit() and 1 <= int(value) <= 12:
        shown = MONTHS[int(value) - 1]
    elif name in _AMOUNTS and isinstance(value, (int, float)):
        shown = money(abs(value), exact=True)
    elif name == "date":
        shown = _day(str(value))
    else:
        shown = escape(str(value))
    return f"{escape(_ARGUMENTS.get(name, name))}: {shown}"


def table_line(row: dict[str, Any]) -> str:
    """One row of a tool's table: what it is, a small second line, the amount."""
    names = [row[name] for name in ("תיאור", "סוג מסמך", "קטגוריה") if row.get(name)]
    small = [row.get("בעיה"), names[1] if len(names) > 1 else row.get("סוג")]
    small = [escape(part) for part in small if part]
    if "תאריך" in row:
        small.append(_day(row["תאריך"]))
    # In a summary every amount is positive and the direction is written.
    comes_in = row["כיוון"] == INCOME if "כיוון" in row else row["סכום"] > 0
    amount = money(abs(row["סכום"]), "strong", exact=True)
    return (
        f'<div><span>{escape(names[0])}<small>{" · ".join(small)}</small></span>'
        f'{f"<b>+{amount}</b>" if comes_in else amount}</div>'
    )


def _facts(result: dict[str, Any]) -> str:
    """The single values in the result. Amounts are the ones with a decimal point."""
    facts = [
        (name, money(value, exact=True) if isinstance(value, float) else escape(str(value)))
        for name, value in result.items()
        if name != "מצב" and not isinstance(value, (list, dict)) and (value or name.startswith("מספר"))
    ]
    return "".join(
        f"<div><span>{escape(name)}</span><span>{value}</span></div>"
        for name, value in facts[:_MOST_FACTS]
    )


def _rows(result: dict[str, Any]) -> str:
    rows = [
        row for value in result.values() if isinstance(value, list) for row in value if "סכום" in row
    ]
    if not rows:
        return ""
    more = len(rows) - _MOST_ROWS
    end = f'<div class="soft">ועוד {more}</div>' if more > 0 else ""
    return f'<div class="answer-table">{"".join(map(table_line, rows[:_MOST_ROWS]))}{end}</div>'


def step_html(number: int, step: Step) -> str:
    asked = " · ".join(_argument(name, value) for name, value in step.arguments.items())
    return (
        f'<div class="step"><div class="step-name">{number}. {escape(step.tool)}</div>'
        f'<div class="soft">{asked or "בלי סינון"}</div>'
        f'<div class="facts">{_facts(step.result)}</div>{_rows(step.result)}</div>'
    )

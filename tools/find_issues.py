"""Tool 2: find issues."""

import pandas as pd

from budget import issues
from tools.base import BudgetData, ToolResult, money, one_of, period


def find_issues(
    data: BudgetData, year: int | None = None, month: int | None = None, type: str | None = None
) -> ToolResult:
    """What the user should look at, with the reason and a question for her."""
    year, month, name = period(data, year, month)
    type = one_of(type, issues.ISSUE_TYPES, "סוג בעיה")
    found = [
        {
            "בעיה": issue.type,
            "תאריך": issue.date.isoformat(),
            "תיאור": issue.description,
            "סכום": money(issue.amount),
            "הסבר": issue.explanation,
            "שאלה": issue.question,
        }
        for issue in issues.find_issues(
            data.transactions, data.documents, year, month, data.saved.dismissed
        )
        if type in (None, issue.type)
    ]
    return ToolResult(
        {"תקופה": name, "מספר בעיות": len(found), "בעיות": found},
        pd.DataFrame(found) if found else None,
    )

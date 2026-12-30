"""Tool 3: summarize a month or a year.

Every number comes from budget/figures.py, like the numbers on the screens.
"""

import pandas as pd

from budget import figures
from budget.saved import month_key
from budget.schema import CATEGORY_BY_NAME, EXPENSE, INCOME, PARTNER_A, PARTNER_B
from tools.base import BudgetData, ToolResult, money, one_of, period
from ui.format import MONTHS


def _one_category(data: BudgetData, category: str, year: int, month: int | None, name: str) -> ToolResult:
    direction = CATEGORY_BY_NAME[category].direction
    detail = "owner" if direction == INCOME else "subcategory"
    table = figures.category_table(data.totals, direction, year, month, detail)
    table = table[table["category"] == category]
    whole, parts = table[table["detail"] == ""], table[table["detail"] != ""]
    by_month = pd.DataFrame(
        {"חודש": MONTHS, "סכום": [money(whole[m].sum()) for m in range(1, 13)]}
    )
    result = {
        "תקופה": name,
        "קטגוריה": category,
        "סכום בתקופה": money(whole["period"].sum()),
        "ממוצע לחודש": money(whole["average"].sum()),
        "סך הכל בשנה": money(whole["year_total"].sum()),
        "פירוט בתקופה": {
            part: money(amount)
            for part, amount in parts.groupby("detail", sort=False)["period"].sum().items()
            if amount
        },
        "לפי חודש": dict(zip(by_month["חודש"], by_month["סכום"])),
    }
    return ToolResult(result, by_month)


def summarize(
    data: BudgetData, year: int | None = None, month: int | None = None, category: str | None = None
) -> ToolResult:
    """Income, expenses and balances, or one category in detail."""
    year, month, name = period(data, year, month)
    category = one_of(category, tuple(CATEGORY_BY_NAME), "קטגוריה")
    if category:
        return _one_category(data, category, year, month, name)

    totals = data.totals
    income = figures.category_table(totals, INCOME, year, month, "owner")
    expense = figures.category_table(totals, EXPENSE, year, month, "subcategory")
    income, expense = (t[(t["detail"] == "") & (t["period"] != 0)] for t in (income, expense))
    both = pd.concat([income.assign(direction=INCOME), expense.assign(direction=EXPENSE)])
    table = pd.DataFrame(
        {
            "כיוון": both["direction"],
            "קטגוריה": both["category"],
            "סוג": both["kind"],
            "סכום": both["period"].map(money),
            "ממוצע לחודש": both["average"].map(money),
        }
    ).reset_index(drop=True)

    rows = data.transactions
    waiting = rows[(rows["year"] == year) & (rows["category"] == "")]
    if month is not None:
        waiting = waiting[waiting["month"] == month]
    year_figures = figures.year_figures(totals, year)
    label = "יתרה שנתית" if month is None else "יתרה חודשית"
    result = {
        "תקופה": name,
        "סך הכנסות": money(income["period"].sum()),
        "סך הוצאות": money(expense["period"].sum()),
        label: money(figures.left_for_savings(totals, year, month).total),
        "יתרה שוטפת": money(figures.current_balance(totals, year, month).total),
        "הכנסות לפי בן זוג": {
            owner: money(income[owner].sum()) for owner in (PARTNER_A, PARTNER_B)
        },
        "לפי קטגוריה": table.to_dict("records"),
        "תנועות בלי קטגוריה שלא נספרו": len(waiting),
        "הכנסה חודשית ממוצעת בשנה": money(year_figures.average_income),
        "הוצאה חודשית ממוצעת בשנה": money(year_figures.average_expense),
        "הוצאות חד-פעמיות בשנה": money(year_figures.non_cash_flow_expense),
        "חיסכון חודשי להוצאות גדולות": money(year_figures.monthly_set_aside),
    }
    if month is None:
        by_month = figures.income_and_expense_by_month(totals, year)
        result["לפי חודש"] = [
            {"חודש": MONTHS[m - 1]}
            | {row.direction: money(row.amount) for row in group.itertuples()}
            for m, group in by_month.groupby("month")
        ]
    else:
        result["החודש נסגר"] = "כן" if month_key(year, month) in data.saved.closed_months else "לא"
    return ToolResult(result, table)

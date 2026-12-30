"""Every number shown on the screens is computed here, never in the UI.

The agent's summary tool should call these same functions, so that the chat
and the screens can never disagree.

`totals` is always the table returned by monthly_totals(). `month` is 1-12,
or None for the whole year.
"""

from dataclasses import dataclass

import pandas as pd

from budget.schema import (
    CASH_FLOW,
    CATEGORIES,
    EXPENSE,
    INCOME,
    NON_CASH_FLOW,
    OWNERS,
)  # fmt: skip

REST = "כל השאר"


@dataclass(frozen=True)
class Balance:
    total: float
    monthly_average: float


@dataclass(frozen=True)
class YearFigures:
    average_income: float
    average_expense: float
    non_cash_flow_expense: float
    monthly_set_aside: float


def _year(totals: pd.DataFrame, year: int) -> pd.DataFrame:
    return totals[totals["year"] == year]


def _period(totals: pd.DataFrame, year: int, month: int | None) -> pd.DataFrame:
    rows = _year(totals, year)
    return rows if month is None else rows[rows["month"] == month]


def _months_with_data(totals: pd.DataFrame, year: int) -> int:
    return max(_year(totals, year)["month"].nunique(), 1)


def _sum(rows: pd.DataFrame, direction: str) -> float:
    return float(rows.loc[rows["direction"] == direction, "amount"].sum())


def _measures(
    rows: pd.DataFrame, keys: list[str], month: int | None, months: int
) -> pd.DataFrame:
    """The value columns of category_table, one row per combination of keys."""
    in_period = rows if month is None else rows[rows["month"] == month]
    by_month = rows.pivot_table(
        index=keys, columns="month", values="amount", aggfunc="sum"
    ).reindex(columns=range(1, 13))
    by_owner = in_period.pivot_table(
        index=keys, columns="owner", values="amount", aggfunc="sum"
    ).reindex(columns=list(OWNERS))
    table = by_month.join(by_owner)
    table["period"] = in_period.groupby(keys)["amount"].sum()
    table["year_total"] = rows.groupby(keys)["amount"].sum()
    table["average"] = table["year_total"] / months
    return table.fillna(0.0).reset_index()


def category_table(
    totals: pd.DataFrame, direction: str, year: int, month: int | None, detail: str
) -> pd.DataFrame:
    """Every category with activity this year, and what it is made of.

    detail is the column that splits a category: "subcategory" or "owner".
    A category's own row has an empty `detail`. Its parts follow it, each with
    the part's name there.

    Value columns: 1 to 12 for the months, one per owner for that owner's part
    of the chosen period, period, average (monthly) and year_total.
    """
    rows = _year(totals, year)
    rows = rows[rows["direction"] == direction]
    months = _months_with_data(totals, year)

    whole = _measures(rows, ["kind", "category"], month, months).assign(detail="")
    named = rows[rows[detail] != ""].rename(columns={detail: "detail"})
    # The owner columns are still needed when the split itself is by owner.
    named = named.assign(owner=rows["owner"])
    parts = _measures(named, ["kind", "category", "detail"], month, months)
    table = pd.concat([whole, parts], ignore_index=True)

    category_order = {category.name: i for i, category in enumerate(CATEGORIES)}
    details = {
        (category.name, name): i
        for category in CATEGORIES
        for i, name in enumerate(
            ("", *(OWNERS if detail == "owner" else category.subcategories))
        )
    }
    table["label"] = table["category"].map({c.name: c.display for c in CATEGORIES})
    table["_category"] = table["category"].map(category_order)
    table["_detail"] = [details[key] for key in zip(table["category"], table["detail"])]
    return (
        table.sort_values(["_category", "_detail"])
        .drop(columns=["_category", "_detail"])
        .reset_index(drop=True)
    )


def left_for_savings(totals: pd.DataFrame, year: int, month: int | None) -> Balance:
    """All income minus all expenses. The dashboard calls it יתרה חודשית."""
    rows = _period(totals, year, month)
    total = _sum(rows, INCOME) - _sum(rows, EXPENSE)
    months = _months_with_data(totals, year) if month is None else 1
    return Balance(total, total / months)


def current_balance(totals: pd.DataFrame, year: int, month: int | None) -> Balance:
    """Cash-flow income minus cash-flow expenses."""
    months = _months_with_data(totals, year) if month is None else 1
    rows = _period(totals, year, month)
    rows = rows[rows["kind"] == CASH_FLOW]
    total = _sum(rows, INCOME) - _sum(rows, EXPENSE)
    return Balance(total, total / months)


def year_figures(totals: pd.DataFrame, year: int) -> YearFigures:
    rows = _year(totals, year)
    months = _months_with_data(totals, year)
    non_cash_flow = _sum(rows[rows["kind"] == NON_CASH_FLOW], EXPENSE)
    return YearFigures(
        average_income=_sum(rows, INCOME) / months,
        average_expense=_sum(rows, EXPENSE) / months,
        non_cash_flow_expense=non_cash_flow,
        monthly_set_aside=non_cash_flow / 12,
    )


def expense_slices(
    totals: pd.DataFrame, year: int, month: int | None, limit: int = 7
) -> pd.DataFrame:
    """The period's largest expense categories, and one last row for the rest.

    Columns: name, amount, share, and members (the categories inside the row).
    """
    rows = _period(totals, year, month)
    rows = rows[rows["direction"] == EXPENSE]
    amounts = rows.groupby("category")["amount"].sum().sort_values(ascending=False)
    amounts = amounts[amounts > 0]
    top, rest = amounts.iloc[:limit], amounts.iloc[limit:]
    slices = [(name, amount, name) for name, amount in top.items()]
    if len(rest):
        slices.append((REST, float(rest.sum()), ", ".join(rest.index)))
    table = pd.DataFrame(slices, columns=["name", "amount", "members"])
    table["share"] = table["amount"] / amounts.sum()
    return table


def income_and_expense_by_month(totals: pd.DataFrame, year: int) -> pd.DataFrame:
    """One row per month and direction."""
    return (
        _year(totals, year)
        .groupby(["month", "direction"], as_index=False)["amount"]
        .sum()
    )

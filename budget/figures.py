"""Every number shown on the screens is computed here, never in the UI.

The agent's summary tool should call these same functions, so that the chat
and the screens can never disagree.

`totals` is always the table returned by monthly_totals(). `month` is 1-12,
or None for the whole year.
"""

from dataclasses import dataclass

import pandas as pd

from budget.schema import CASH_FLOW, CATEGORIES, EXPENSE, INCOME, NON_CASH_FLOW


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


def category_table(
    totals: pd.DataFrame, direction: str, year: int, month: int | None
) -> pd.DataFrame:
    """Rows: every category with activity this year, in the agreed order.

    Columns: kind, category, label, period, average, year_total, and one
    column per owner holding that owner's part of the chosen period.
    """
    year_rows = _year(totals, year)
    year_rows = year_rows[year_rows["direction"] == direction]
    period_rows = _period(year_rows, year, month)
    keys = ["kind", "category"]

    table = year_rows.groupby(keys)["amount"].sum().rename("year_total").to_frame()
    table["average"] = table["year_total"] / _months_with_data(totals, year)
    table["period"] = period_rows.groupby(keys)["amount"].sum()
    by_owner = period_rows.pivot_table(
        index=keys, columns="owner", values="amount", aggfunc="sum"
    )
    table = table.join(by_owner).fillna(0.0).reset_index()

    order = {category.name: i for i, category in enumerate(CATEGORIES)}
    labels = {category.name: category.display for category in CATEGORIES}
    table["label"] = table["category"].map(labels)
    return table.sort_values("category", key=lambda names: names.map(order)).reset_index(
        drop=True
    )


def left_for_savings(totals: pd.DataFrame, year: int, month: int | None) -> Balance:
    """All income minus all expenses."""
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


def expense_shares(totals: pd.DataFrame, year: int, month: int | None) -> pd.DataFrame:
    """Each expense category's part of the period's expenses, largest first."""
    table = category_table(totals, EXPENSE, year, month)
    table = table[table["period"] > 0].copy()
    table["share"] = table["period"] / table["period"].sum()
    return table.sort_values("share", ascending=False)[
        ["category", "period", "share"]
    ].reset_index(drop=True)


def income_and_expense_by_month(totals: pd.DataFrame, year: int) -> pd.DataFrame:
    """One row per month and direction."""
    return (
        _year(totals, year)
        .groupby(["month", "direction"], as_index=False)["amount"]
        .sum()
    )

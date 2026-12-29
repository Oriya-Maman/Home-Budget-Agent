import pandas as pd
import pytest

from budget import figures
from budget.schema import (
    CASH_FLOW, EXPENSE, INCOME, JOINT, NON_CASH_FLOW, PARTNER_A, PARTNER_B,
)  # fmt: skip

TOTALS = pd.DataFrame(
    [
        (2026, 1, "משכורת", INCOME, CASH_FLOW, PARTNER_A, 10000.0),
        (2026, 1, "מתנות", INCOME, NON_CASH_FLOW, PARTNER_B, 500.0),
        (2026, 1, "סופר", EXPENSE, CASH_FLOW, JOINT, 3000.0),
        (2026, 2, "משכורת", INCOME, CASH_FLOW, PARTNER_A, 10000.0),
        (2026, 2, "סופר", EXPENSE, CASH_FLOW, JOINT, 1000.0),
        (2026, 2, "חופשות", EXPENSE, NON_CASH_FLOW, JOINT, 12000.0),
        (2025, 12, "סופר", EXPENSE, CASH_FLOW, JOINT, 999.0),
    ],
    columns=["year", "month", "category", "direction", "kind", "owner", "amount"],
)


def test_balances_for_a_month():
    assert figures.left_for_savings(TOTALS, 2026, 2).total == -3000
    assert figures.current_balance(TOTALS, 2026, 2).total == 9000


def test_balances_for_the_year():
    assert figures.left_for_savings(TOTALS, 2026, None) == figures.Balance(4500, 2250)
    assert figures.current_balance(TOTALS, 2026, None) == figures.Balance(16000, 8000)


def test_year_figures():
    assert figures.year_figures(TOTALS, 2026) == figures.YearFigures(
        average_income=10250,
        average_expense=8000,
        non_cash_flow_expense=12000,
        monthly_set_aside=1000,
    )


def test_category_table_keeps_categories_with_nothing_this_month():
    table = figures.category_table(TOTALS, EXPENSE, 2026, 1).set_index("category")
    assert list(table.index) == ["סופר", "חופשות"]
    assert table.loc["סופר", ["period", "average", "year_total"]].tolist() == [3000, 2000, 4000]
    assert table.loc["חופשות", ["period", "average", "year_total"]].tolist() == [0, 6000, 12000]


def test_category_table_splits_income_between_partners():
    table = figures.category_table(TOTALS, INCOME, 2026, 1).set_index("category")
    assert table.loc["משכורת", [PARTNER_A, PARTNER_B]].tolist() == [10000, 0]
    assert table.loc["מתנות", [PARTNER_A, PARTNER_B]].tolist() == [0, 500]


def test_expense_shares_are_largest_first_and_add_up():
    shares = figures.expense_shares(TOTALS, 2026, 2)
    assert shares["category"].tolist() == ["חופשות", "סופר"]
    assert shares["share"].sum() == pytest.approx(1)

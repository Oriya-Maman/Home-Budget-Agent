import pandas as pd
import pytest

from budget import figures
from budget.preview import monthly_totals
from budget.schema import (
    CASH_FLOW, CATEGORY_BY_NAME, EXPENSE, INCOME, JOINT, NON_CASH_FLOW, PARTNER_A, PARTNER_B,
)  # fmt: skip

BIG, SMALL = "קניות גדולות", "השלמות"
TOTALS = pd.DataFrame(
    [
        (2026, 1, "משכורת", "", INCOME, CASH_FLOW, PARTNER_A, 10000.0),
        (2026, 1, "מתנות", "", INCOME, NON_CASH_FLOW, PARTNER_A, 200.0),
        (2026, 1, "מתנות", "", INCOME, NON_CASH_FLOW, PARTNER_B, 300.0),
        (2026, 1, "סופר", SMALL, EXPENSE, CASH_FLOW, JOINT, 1000.0),
        (2026, 1, "סופר", BIG, EXPENSE, CASH_FLOW, JOINT, 2000.0),
        (2026, 2, "משכורת", "", INCOME, CASH_FLOW, PARTNER_A, 10000.0),
        (2026, 2, "סופר", BIG, EXPENSE, CASH_FLOW, JOINT, 1000.0),
        (2026, 2, "קורסים", "", EXPENSE, NON_CASH_FLOW, JOINT, 12000.0),
        (2025, 12, "סופר", BIG, EXPENSE, CASH_FLOW, JOINT, 999.0),
    ],
    columns=[
        "year", "month", "category", "subcategory", "direction", "kind", "owner", "amount",
    ],
)  # fmt: skip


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


def _rows(table, *columns):
    return {
        (row["category"], row["detail"]): [row[c] for c in columns]
        for _, row in table.iterrows()
    }


def test_expense_table_opens_into_sub_categories():
    table = figures.category_table(TOTALS, EXPENSE, 2026, 1, "subcategory")
    assert _rows(table, "period", 1, 2, 3, "average", "year_total") == {
        ("סופר", ""): [3000, 3000, 1000, 0, 2000, 4000],
        ("סופר", BIG): [2000, 2000, 1000, 0, 1500, 3000],
        ("סופר", SMALL): [1000, 1000, 0, 0, 500, 1000],
        ("קורסים", ""): [0, 0, 12000, 0, 6000, 12000],
    }
    assert table["detail"].tolist() == ["", BIG, SMALL, ""]


def test_income_table_splits_between_partners():
    table = figures.category_table(TOTALS, INCOME, 2026, 1, "owner")
    assert _rows(table, PARTNER_A, PARTNER_B, "period") == {
        ("משכורת", ""): [10000, 0, 10000],
        ("משכורת", PARTNER_A): [10000, 0, 10000],
        ("מתנות", ""): [200, 300, 500],
        ("מתנות", PARTNER_A): [200, 0, 200],
        ("מתנות", PARTNER_B): [0, 300, 300],
    }


def test_expense_slices_fold_the_small_ones_together():
    slices = figures.expense_slices(TOTALS, 2026, 2, limit=1)
    assert slices["name"].tolist() == ["קורסים", figures.REST]
    assert slices["members"].tolist() == ["קורסים", "סופר"]
    assert slices["share"].sum() == pytest.approx(1)


def test_sample_numbers_use_only_agreed_names():
    for row in monthly_totals().itertuples():
        allowed = CATEGORY_BY_NAME[row.category].subcategories or ("",)
        assert row.subcategory in allowed

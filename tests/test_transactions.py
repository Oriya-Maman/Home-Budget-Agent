import pandas as pd
import pytest

from budget.figures import left_for_savings
from budget.review import apply_decisions, choose_category, choose_kind, waiting_for_review
from budget.schema import CASH_FLOW, INTERNAL_TRANSFER, NON_CASH_FLOW
from budget.transactions import load_transactions, monthly_totals


@pytest.fixture(scope="module")
def rows():
    return load_transactions()


def test_totals_leave_out_internal_transfers_and_rows_without_a_category(rows):
    totals = monthly_totals(rows)
    assert not totals["category"].isin(["", INTERNAL_TRANSFER]).any()
    counted = rows[~rows["category"].isin(["", INTERNAL_TRANSFER])]
    assert left_for_savings(totals, 2026, None).total == pytest.approx(counted["amount"].sum())


def test_a_refund_makes_the_expense_smaller(rows):
    refund = rows[(rows["direction"] == "הוצאה") & (rows["amount"] > 0)]
    assert len(refund)
    assert (refund["value"] < 0).all()


def test_approving_a_category_counts_the_row_and_removes_it_from_the_list(rows):
    row = waiting_for_review(rows, 2026, 12).iloc[0]
    after = apply_decisions(rows, {row["id"]: choose_category("לימודים", "ציוד לימודי")})
    assert row["id"] not in waiting_for_review(after, 2026, 12)["id"].tolist()
    before_total = left_for_savings(monthly_totals(rows), 2026, 12).total
    after_total = left_for_savings(monthly_totals(after), 2026, 12).total
    assert after_total == pytest.approx(before_total + row["amount"])
    assert rows.loc[rows["id"] == row["id"], "category"].item() == ""


@pytest.mark.parametrize("one_off, kind", [(True, NON_CASH_FLOW), (False, CASH_FLOW)])
def test_a_big_one_off_expense_is_asked_about_once(rows, one_off, kind):
    waiting = waiting_for_review(rows, 2026, None)
    big = waiting[waiting["category"] != ""]
    assert (big["value"] > 1000).all() and len(big)
    decisions = {id_: choose_kind(one_off) for id_ in big["id"]}
    after = apply_decisions(rows, decisions)
    assert (after.loc[after["id"].isin(big["id"]), "kind"] == kind).all()
    assert (waiting_for_review(after, 2026, None)["category"] == "").all()


def test_monthly_payments_are_not_called_one_off(rows):
    waiting = waiting_for_review(rows, 2026, None)
    assert not waiting["subcategory"].isin(["שכר דירה", "שכר לימוד"]).any()


def test_totals_have_the_columns_the_figures_need(rows):
    totals = monthly_totals(rows)
    assert isinstance(totals, pd.DataFrame)
    assert list(totals) == [
        "year", "month", "category", "subcategory", "direction", "kind", "owner", "amount",
    ]  # fmt: skip

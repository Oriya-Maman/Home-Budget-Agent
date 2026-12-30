"""בדיקות נוספות לנתוני הדוגמה: שהסכומים, התאריכים והקשרים בין הקבצים הגיוניים.

הבדיקות רק קוראות את הקבצים ולא משנות אותם.
העמודות, הקטגוריות ודף התשובות נבדקים ב-test_data.py.
"""

import csv
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

import pytest

from budget.schema import (
    CATEGORY_BY_NAME, EXPENSE, INCOME, JOINT, LARGE_GROCERIES, LARGE_GROCERIES_FROM,
    PARTNER_A, PARTNER_B, SMALL_GROCERIES, STATUS_OK, STATUS_REVIEW,
)  # fmt: skip

DATA = Path(__file__).parents[1] / "data"
SOURCE_OF_FILE = {"bank.csv": "בנק", "credit.csv": "אשראי", "bit.csv": "ביט/פייבוקס"}
MONTHS = range(1, 13)


def read(name):
    with open(DATA / name, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def month_of(row):
    return int(row["date"][5:7])


def direction_of(row):
    category = CATEGORY_BY_NAME.get(row["category"])
    return category.direction if category else None


def bank_payments(description):
    """כל התנועות בבנק עם התיאור הזה: חודש -> סכום."""
    return {month_of(r): float(r["amount"]) for r in read("bank.csv") if r["description"] == description}


@pytest.fixture(scope="module")
def transactions():
    return [row for name in SOURCE_OF_FILE for row in read(name)]


@pytest.mark.parametrize("name", [*SOURCE_OF_FILE, "documents.csv"])
def test_amounts_are_real_numbers(name):
    """כל סכום הוא מספר, לא אפס, ועם שתי ספרות אגורות לכל היותר."""
    for row in read(name):
        assert re.fullmatch(r"-?\d+(\.\d{1,2})?", row["amount"]), row
        assert float(row["amount"]) != 0, row


@pytest.mark.parametrize("name", [*SOURCE_OF_FILE, "documents.csv"])
def test_dates_are_in_2026_and_in_order(name):
    """כל תאריך קיים בלוח השנה, שייך ל-2026, והשורות מסודרות לפי תאריך."""
    dates = [date.fromisoformat(row["date"]) for row in read(name)]
    assert {day.year for day in dates} == {2026}
    assert dates == sorted(dates)
    assert {day.month for day in dates} == set(MONTHS)


@pytest.mark.parametrize("name, source", SOURCE_OF_FILE.items())
def test_every_row_is_in_the_file_of_its_source(name, source):
    """אין תנועת אשראי בקובץ הבנק, ולהפך. לכל תנועה יש תיאור."""
    for row in read(name):
        assert row["source"] == source, row
        assert row["description"].strip(), row


def test_every_agreed_category_has_an_example(transactions):
    """לכל קטגוריה ברשימה יש לפחות תנועה אחת בנתונים."""
    assert set(CATEGORY_BY_NAME) <= {row["category"] for row in transactions}


def test_income_is_positive_and_expenses_are_negative(transactions):
    """הכנסה בפלוס והוצאה במינוס. היוצא מן הכלל היחיד הוא ההחזר על הנעליים."""
    for row in transactions:
        if direction_of(row) == INCOME:
            assert float(row["amount"]) > 0, row
    refunds = [
        row["description"] for row in transactions
        if direction_of(row) == EXPENSE and float(row["amount"]) > 0
    ]  # fmt: skip
    assert refunds == ["זיכוי חנות נעליים"]


def test_income_belongs_to_a_partner_and_expenses_are_joint(transactions):
    """המשכורת של נועה, העסק של יואב, וכל ההוצאות משותפות."""
    for row in transactions:
        if direction_of(row) == INCOME:
            assert row["owner"] in (PARTNER_A, PARTNER_B), row
        else:
            assert row["owner"] == JOINT, row
        if row["category"] == "משכורת":
            assert row["owner"] == PARTNER_A, row
        if row["category"] == "העברה מהעסק":
            assert row["owner"] == PARTNER_B, row


def test_only_rows_without_a_category_wait_for_review(transactions):
    """תנועה בלי קטגוריה היא "לבדיקה", וכל השאר "תקין"."""
    for row in transactions:
        assert row["status"] == (STATUS_OK if row["category"] else STATUS_REVIEW), row


def test_groceries_are_split_at_400(transactions):
    """קנייה בסופר של 400 ש"ח ומעלה היא "קניות גדולות", ופחות מזה "השלמות"."""
    for row in transactions:
        if row["category"] == "סופר":
            large = -float(row["amount"]) >= LARGE_GROCERIES_FROM
            assert row["subcategory"] == (LARGE_GROCERIES if large else SMALL_GROCERIES), row


def test_only_the_planted_charges_appear_twice(transactions):
    """אין חיובים כפולים בטעות, אלא רק אלה ששתלנו ורשמנו בדף התשובות."""
    same = defaultdict(set)
    for row in transactions:
        same[row["source"], row["date"], row["description"], row["amount"]].add(row["id"])
    found = [ids for ids in same.values() if len(ids) > 1]
    planted = [set(case["ids"].split()) for case in read("planted_cases.csv") if case["type"] == "חיוב כפול"]
    assert sorted(map(sorted, found)) == sorted(map(sorted, planted))


def test_salary_matches_the_payslip_except_in_april():
    """המשכורת בבנק שווה לתלוש. רק באפריל חסרים 180 ש"ח, בכוונה."""
    slips = {month_of(r): float(r["amount"]) for r in read("documents.csv") if r["doc_type"] == "תלוש שכר"}
    paid = bank_payments("משכורת חברת אלומה")
    assert set(slips) == set(paid) == set(MONTHS)
    missing = {month: slips[month] - paid[month] for month in MONTHS if slips[month] != paid[month]}
    assert missing == {4: 180}


def test_rent_bill_matches_the_bank_except_in_september():
    """הפירוט בחשבון מסתכם לסכום שלו, וכל חלק שולם בבנק. רק בספטמבר חסר שכר הדירה."""
    bills = [row for row in read("documents.csv") if row["doc_type"] == "חשבון שכר דירה"]
    assert [month_of(row) for row in bills] == list(MONTHS)
    paid = {part: bank_payments(f"העברה לבעל הדירה - {part}") for part in ("שכר דירה", "חשמל", "מים")}
    not_paid = []
    for bill in bills:
        parts = {}
        for item in bill["details"].split("; "):
            part, amount = item.rsplit(" ", 1)
            parts[part] = float(amount)
        assert set(parts) == set(paid), bill
        assert sum(parts.values()) == pytest.approx(float(bill["amount"])), bill
        for part, amount in parts.items():
            if month_of(bill) not in paid[part]:
                not_paid.append((month_of(bill), part))
            else:
                assert -paid[part][month_of(bill)] == pytest.approx(amount), bill
    assert not_paid == [(9, "שכר דירה")]


def test_monthly_bit_settlement_equals_the_bit_file():
    """ההתחשבנות החודשית בבנק שווה לסך כל התנועות של אותו חודש בביט ובפייבוקס."""
    settled = bank_payments("התחשבנות חודשית ביט/פייבוקס")
    assert set(settled) == set(MONTHS)
    for month in MONTHS:
        total = sum(float(row["amount"]) for row in read("bit.csv") if month_of(row) == month)
        assert settled[month] == pytest.approx(total), month

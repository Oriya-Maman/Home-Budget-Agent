"""Checks that the files in data/ match the generator and the agreed columns."""

import csv
from pathlib import Path

from budget.schema import (
    CATEGORY_BY_NAME, DOCUMENT_COLUMNS, INTERNAL_TRANSFER, SOURCES, TRANSACTION_COLUMNS,
)  # fmt: skip
from data import generate

DATA = Path(__file__).parents[1] / "data"
TRANSACTION_FILES = ("bank.csv", "credit.csv", "bit.csv")


def read(name):
    with open(DATA / name, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def all_transactions():
    return [row for name in TRANSACTION_FILES for row in read(name)]


def test_generator_recreates_exactly_the_saved_files(tmp_path, monkeypatch):
    monkeypatch.setattr(generate, "FOLDER", tmp_path)
    generate.main()
    created = sorted(path.name for path in tmp_path.iterdir())
    assert created == sorted(path.name for path in DATA.glob("*.csv"))
    for name in created:
        # splitlines: Git on Windows may change the line endings.
        assert (tmp_path / name).read_bytes().splitlines() == (DATA / name).read_bytes().splitlines()


def test_columns_and_ids():
    for name in TRANSACTION_FILES:
        assert list(read(name)[0]) == list(TRANSACTION_COLUMNS)
    assert list(read("documents.csv")[0]) == list(DOCUMENT_COLUMNS)
    ids = [row["id"] for row in all_transactions() + read("documents.csv")]
    assert len(ids) == len(set(ids))


def test_every_category_is_from_the_agreed_list():
    for row in all_transactions():
        assert row["source"] in SOURCES
        if row["category"] in ("", INTERNAL_TRANSFER):
            assert row["kind"] == row["subcategory"] == ""
            continue
        category = CATEGORY_BY_NAME[row["category"]]
        assert row["kind"] == category.kind
        assert row["subcategory"] in (category.subcategories or ("",))


def test_answer_key_points_to_real_rows():
    ids = {row["id"] for row in all_transactions() + read("documents.csv")}
    for case in read("planted_cases.csv"):
        assert set(case["ids"].split()) <= ids


def test_card_charge_in_the_bank_equals_last_months_purchases():
    credit = read("credit.csv")
    charges = [row for row in read("bank.csv") if row["description"] == "חיוב כרטיס אשראי"]
    for charge in charges[1:]:  # January pays for purchases of the year before
        month = int(charge["date"][5:7]) - 1
        bought = sum(float(r["amount"]) for r in credit if int(r["date"][5:7]) == month)
        assert abs(bought - float(charge["amount"])) < 0.01

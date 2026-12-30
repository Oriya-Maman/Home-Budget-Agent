from pathlib import Path

from budget.schema import (
    CATEGORIES, CATEGORY_NAMES, DOCUMENT_COLUMNS, EXPENSE, INCOME, TRANSACTION_COLUMNS,
)  # fmt: skip

CONTRACT = Path(__file__).parents[1] / "docs" / "data-contract.md"


def test_category_names_are_unique():
    assert len(set(CATEGORY_NAMES)) == len(CATEGORIES) + 1


def test_contract_lists_the_columns_in_order():
    rows = [
        [cell.strip() for cell in line.split("|")[1:3]]
        for line in CONTRACT.read_text(encoding="utf-8").splitlines()
        if line.startswith("| `")
    ]
    expected = [*TRANSACTION_COLUMNS.items(), *DOCUMENT_COLUMNS.items()]
    assert [(name.strip("`"), hebrew.split(" בש״ח")[0]) for name, hebrew in rows] == expected


def test_contract_lists_the_categories_with_their_details():
    documented, heading = [], ()
    for line in CONTRACT.read_text(encoding="utf-8").splitlines():
        if line.startswith("### "):
            direction, kind = line.removeprefix("### ").split(": ")
            heading = ({"הכנסות": INCOME, "הוצאות": EXPENSE}[direction], kind)
        elif line.startswith("## "):
            heading = ()
        elif heading and line.startswith("- **"):
            name, _, details = line.removeprefix("- **").partition("**")
            names = tuple(details.removeprefix(": ").split(", ")) if details else ()
            documented.append((name, *heading, names))
    assert documented == [
        (c.name, c.direction, c.kind, c.subcategories) for c in CATEGORIES
    ]

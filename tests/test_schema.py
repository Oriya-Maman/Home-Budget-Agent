from pathlib import Path

from budget.schema import CATEGORY_NAMES, CATEGORIES, DOCUMENT_COLUMNS, TRANSACTION_COLUMNS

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


def test_contract_lists_the_categories_by_direction_and_kind():
    documented, direction = [], None
    for line in CONTRACT.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            direction = {"הכנסות": "הכנסה", "הוצאות": "הוצאה"}.get(line.split(" של ")[-1])
        elif direction and line.startswith("- **"):
            kind, names = line.removeprefix("- **").split(":** ")
            documented += [(name, direction, kind) for name in names.split(", ")]
    assert documented == [(c.name, c.direction, c.kind) for c in CATEGORIES]

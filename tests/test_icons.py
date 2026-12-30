import json
from pathlib import Path

from budget.schema import CATEGORIES
from ui import icons


def test_every_category_and_sub_category_has_a_drawing():
    path = Path(icons.__file__).parent / "icons.json"
    drawings = json.loads(path.read_text(encoding="utf-8"))
    names = {name for c in CATEGORIES for name in (c.name, *c.subcategories)}
    assert names <= set(drawings)


def test_an_unknown_name_still_gets_a_drawing():
    assert icons.icon("קטגוריה חדשה", "#fff").startswith("<img")

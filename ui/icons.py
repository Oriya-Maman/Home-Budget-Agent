"""The two-color icons (Phosphor Icons, MIT license in icons-license.txt).

icons.json holds one drawing for every category and sub-category, by its Hebrew
name, and a few more for the screens. A new category without a drawing gets the
three-dots one.
"""

import json
from functools import cache
from pathlib import Path
from urllib.parse import quote

_OTHER = "הוצאה שוטפת אחרת"
_LINE = "#4A1D14"


@cache
def _drawings() -> dict[str, str]:
    return json.loads((Path(__file__).parent / "icons.json").read_text(encoding="utf-8"))


@cache
def icon_url(name: str, fill: str, line: str = _LINE) -> str:
    """The drawing as an image address, with its two colors."""
    svg = _drawings().get(name, _drawings()[_OTHER])
    svg = svg.replace("<svg ", f'<svg fill="{line}" ', 1).replace('class="f"', f'fill="{fill}"')
    return f"data:image/svg+xml,{quote(svg)}"


def icon(name: str, fill: str) -> str:
    """The drawing as HTML. Its size follows the font size around it."""
    return f'<img class="icon" alt="" src="{icon_url(name, fill)}">'

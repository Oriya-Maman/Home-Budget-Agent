"""Colors. The layout is in style.css, and colors for controls are in .streamlit/config.toml."""

from pathlib import Path

import streamlit as st

from budget.schema import CATEGORIES
from ui.icons import icon_url

INK, MUTED, LINE = "#4A1D14", "#85594A", "#F5EAD2"
ACCENT, SOFT_BAR = "#E8622A", "#FFD98A"
INCOME_COLOR, EXPENSE_COLOR = "#F2A900", "#8A3B22"
PARTNER_COLORS = ("#FFC233", "#F28A4B")
PART_COLORS = ("#F28A4B", "#A9B65A", "#FFC233", "#D39A5F", "#DD6B45")

# Background of a square and the second color of its icon.
_BANANA, _PEACH, _SAND = ("#FFEDB5", "#FFC233"), ("#FFE0CC", "#F28A4B"), ("#F3E2CF", "#D39A5F")
_OLIVE, _CLAY, _APRICOT = ("#EDEFD0", "#A9B65A"), ("#FBD9CC", "#DD6B45"), ("#FFE8C2", "#F9A93A")
_SQUARES = {
    "משכורת": _BANANA, "העברה מהעסק": _PEACH, "מענקים": _OLIVE, "מלגות": _CLAY,
    "מתנות": _APRICOT, "הכנסה אחרת": _SAND,
    "דיור": _APRICOT, "חשבונות": _SAND, "סופר": _PEACH, "דלק ותחבורה": _BANANA,
    "ביטוחים ובריאות": _CLAY, "לימודים": _OLIVE, "תקשורת ומנויים": _BANANA,
    "ביגוד וטיפוח": _OLIVE, "אוכל בחוץ": _PEACH, "פנאי": _CLAY, "תרומות": _APRICOT,
    "עמלות": _SAND, "הוצאה שוטפת אחרת": _BANANA,
    "רכב": _OLIVE, "בית": _PEACH, "קורסים": _APRICOT, "חופשות": _CLAY,
    "הוצאה חד-פעמית אחרת": _SAND,
}  # fmt: skip

# Pie colors. The large categories always keep the same one.
SLICE_COLORS = (
    "#E8622A", "#F5BE3B", "#6B2A1C", "#F6A56B", "#7C8B3A",
    "#E3B878", "#A8452A", "#D98C8C", "#9C6B1E", "#C9CF8E",
)  # fmt: skip
SLICE_OF = dict(
    zip(
        ("דיור", "סופר", "חופשות", "לימודים", "דלק ותחבורה", "חשבונות", "ביטוחים ובריאות",
         "אוכל בחוץ", "ביגוד וטיפוח", "פנאי"),
        SLICE_COLORS,
    )
)  # fmt: skip
REST_COLOR = "#EFE3CF"
DARK_SLICES = ("#6B2A1C", "#A8452A", "#9C6B1E")  # these take white text

_SCREEN_ICONS = {"expenses": "basket", "income": "wallet", "dashboard": "chart-pie-slice"}


def category_colors(name: str) -> tuple[str, str]:
    """Background and icon color. A new category gets one of the same six pairs."""
    pairs = (_BANANA, _PEACH, _SAND, _OLIVE, _CLAY, _APRICOT)
    order = [category.name for category in CATEGORIES]
    return _SQUARES.get(name) or pairs[order.index(name) % len(pairs)]


_CSS = (Path(__file__).parent / "style.css").read_text(encoding="utf-8")


def apply_theme() -> None:
    st.html(f"<style>{_CSS}</style>")


def mark_top_bar(current: str, waiting: int) -> None:
    """current is the open screen. waiting is the number on the agent's button."""
    screens = "".join(
        f".st-key-screen-{name} a::before {{ background-image: "
        f"url(\"{icon_url(picture, '#FFB23E', '#fff' if name == current else INK)}\"); }}"
        for name, picture in _SCREEN_ICONS.items()
    )
    count = f'"{waiting}"' if waiting else "none"
    st.html(
        f"<style>{screens}"
        f".st-key-screen-{current} a {{ background: {INK} !important; }}"
        f".st-key-screen-{current} a * {{ color: #fff !important; }}"
        f'[data-testid="stExpandSidebarButton"]::before {{ background-image: '
        f"url(\"{icon_url('chat-circle-dots', ACCENT, '#fff')}\"); }}"
        f'[data-testid="stExpandSidebarButton"] > :last-child::after {{ content: {count}; }}'
        "</style>"
    )

"""The yearly table: every category with its twelve months side by side."""

from html import escape

import pandas as pd
import streamlit as st

from budget.schema import KINDS
from ui.format import MONTHS, number

# Column in the figures table -> heading on the screen.
_COLUMNS: dict[str | int, str] = {
    **{month: name for month, name in enumerate(MONTHS, start=1)},
    "year_total": "סה״כ",
    "average": "ממוצע",
}


def _line(name: str, row: pd.Series, css: str = "") -> str:
    cells = "".join(f'<td class="num">{number(row[key])}</td>' for key in _COLUMNS)
    return f'<tr class="{css}"><th scope="row">{escape(name)}</th>{cells}</tr>'


def show_year_table(table: pd.DataFrame, total_label: str) -> None:
    """table comes from category_table(). Only whole categories are shown."""
    rows = table[table["detail"] == ""]
    lines = []
    for kind in KINDS:
        group = rows[rows["kind"] == kind]
        lines += [_line(row["label"], row) for _, row in group.iterrows()]
        lines.append(_line(f"סה״כ {kind}", group[list(_COLUMNS)].sum(), "sum"))
    lines.append(_line(total_label, rows[list(_COLUMNS)].sum(), "sum"))
    heads = "".join(f'<th scope="col">{title}</th>' for title in _COLUMNS.values())
    st.html(
        '<div class="year-table" tabindex="0" role="region" aria-label="כל החודשים">'
        f"<table><thead><tr><th></th>{heads}</tr></thead>"
        f"<tbody>{''.join(lines)}</tbody></table></div>"
    )

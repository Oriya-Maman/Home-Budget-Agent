"""The category table shared by the expenses and income screens."""

from html import escape

import pandas as pd
import streamlit as st

from budget.schema import KINDS
from ui.format import MONTHS, number

# Column in the figures table -> heading on the screen.
Columns = dict[str | int, str]

SUMMARY_COLUMNS: Columns = {"average": "ממוצע חודשי", "year_total": "סה״כ שנתי"}
YEAR_COLUMNS: Columns = {
    **{month: name for month, name in enumerate(MONTHS, start=1)},
    "year_total": "סה״כ",
    "average": "ממוצע",
}


def _line(name: str, row: pd.Series, columns: Columns, css: str = "") -> str:
    cells = "".join(
        f'<span class="num c-{key}">{number(row[key])}</span>' for key in columns
    )
    return f'<div class="row {css}"><span>{escape(name)}</span>{cells}</div>'


def _category(rows: pd.DataFrame, columns: Columns) -> str:
    """A category's row. When it has parts, clicking it opens them."""
    whole, parts = rows.iloc[0], rows.iloc[1:]
    line = _line(whole["label"], whole, columns)
    if parts.empty:
        return f'<div class="item">{line}</div>'
    inner = "".join(
        _line(part["detail"], part, columns, "part") for _, part in parts.iterrows()
    )
    return f'<details class="item"><summary>{line}</summary>{inner}</details>'


def _group(kind: str, rows: pd.DataFrame, columns: Columns) -> str:
    heads = "".join(
        f'<span class="c-{key}">{escape(title)}</span>' for key, title in columns.items()
    )
    body = "".join(
        _category(category, columns)
        for _, category in rows.groupby("category", sort=False)
    )
    total = rows.loc[rows["detail"] == "", list(columns)].sum()
    return (
        f'<div class="row head"><span>{escape(kind)}</span>{heads}</div>{body}'
        + _line(f"סה״כ {kind}", total, columns, "total")
    )


def show_category_sheet(table: pd.DataFrame, columns: Columns, total_label: str) -> None:
    """One card per kind (cash-flow, non-cash-flow) and a grand total."""
    year_view = columns is YEAR_COLUMNS
    css = "sheet year" if year_view else f"sheet cols-{len(columns)}"
    size = f"--cols: {len(columns)}"

    def card(content: str) -> str:
        return (
            f'<div class="{css}" style="{size}" tabindex="0">'
            f'<div class="sheet-inner">{content}</div></div>'
        )

    cards = [
        card(_group(kind, table[table["kind"] == kind], columns))
        for kind in KINDS
        if (table["kind"] == kind).any()
    ]
    total = table.loc[table["detail"] == "", list(columns)].sum()
    cards.append(card(_line(total_label, total, columns, "grand")))
    st.html("".join(cards))

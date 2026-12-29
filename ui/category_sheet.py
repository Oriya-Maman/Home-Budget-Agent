"""The category table shared by the expenses and income screens."""

from html import escape

import pandas as pd
import streamlit as st

from budget.schema import KINDS
from ui.format import number

# Column in the figures table -> heading on the screen.
Columns = dict[str, str]


def _cells(row: pd.Series, columns: Columns) -> str:
    return "".join(
        f'<span class="num {key if key == "average" else ""} {"soft" if key in ("average", "year_total") else "strong"}">'
        f"{number(row[key])}</span>"
        for key in columns
    )


def _group(kind: str, rows: pd.DataFrame, columns: Columns) -> str:
    heads = "".join(
        f'<span class="{"average" if key == "average" else ""}">{escape(title)}</span>'
        for key, title in columns.items()
    )
    body = "".join(
        f'<details><summary class="row"><span>{escape(row["label"])}</span>'
        f"{_cells(row, columns)}</summary>"
        '<div class="detail">התנועות של הקטגוריה יופיעו כאן כשיתווספו הנתונים.</div>'
        "</details>"
        for _, row in rows.iterrows()
    )
    total = _cells(rows[list(columns)].sum(), columns)
    return (
        f'<div class="row head"><span>{escape(kind)}</span>{heads}</div>{body}'
        f'<div class="row total"><span>סה״כ {escape(kind)}</span>{total}</div>'
    )


def show_category_sheet(table: pd.DataFrame, columns: Columns, total_label: str) -> None:
    """One card per kind (cash-flow, non-cash-flow) and a grand total."""
    size = f"--cols: {len(columns)}; --min: {10 + 5.2 * len(columns):.0f}rem"
    cards = "".join(
        f'<div class="sheet cols-{len(columns)}" style="{size}"><div class="sheet-inner">'
        f"{_group(kind, table[table['kind'] == kind], columns)}</div></div>"
        for kind in KINDS
        if (table["kind"] == kind).any()
    )
    total = _cells(table[list(columns)].sum(), columns)
    st.html(
        f'{cards}<div class="grand cols-{len(columns)}" style="{size}"><div class="sheet-inner row">'
        f"<span>{escape(total_label)}</span>{total}</div></div>"
    )

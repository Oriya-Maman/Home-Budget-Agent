"""The yellow header and the category squares."""

from html import escape

import pandas as pd
import streamlit as st

from budget.schema import CATEGORIES, KINDS
from ui.breakdown import open_breakdown
from ui.format import money
from ui.icons import icon
from ui.theme import category_colors


def _open_agent() -> None:
    st.session_state.open_agent = True


def _note(label: str, value: float, meaning: str = "") -> str:
    """meaning explains the number, on hover or on a tap."""
    text = f'{label} {money(value, "strong")}'
    if not meaning:
        return f'<span class="note">{text}</span>'
    return (
        f'<span class="note explained" tabindex="0">{text}'
        f'<span class="meaning" role="tooltip">{meaning}</span></span>'
    )


def show_header(title: str, amount: float, picture: str, *notes: tuple) -> None:
    """The main number of the screen. Each note is a label, a smaller number and maybe its meaning."""
    small = "".join(_note(*note) for note in notes)
    waiting = len(st.session_state.waiting)
    with st.container(key="header"):
        st.html(
            f'<div class="header-text"><h1>{title}</h1>{money(amount, "big")}'
            f'<div class="notes">{small}</div></div>'
            f'<div class="picture">{icon(picture, "#F07A3A")}</div>'
        )
        if waiting:
            count = "תנועה אחת" if waiting == 1 else f"{waiting} תנועות"
            st.button(f"{count} לבדיקה", key="to-review", on_click=_open_agent)


def _square(number: str, category, kind: str, row: pd.Series | None, whole_year: bool) -> None:
    amount = 0.0 if row is None else row["period"]
    back, fill = category_colors(category.name)
    with st.container(key=f"square-{number}"):
        average = (
            f'<div class="per-month">{money(row["average"])} לחודש</div>'
            if amount and whole_year
            else ""
        )
        st.html(
            f"<style>.st-key-square-{number} {{ background: {back}; }}</style>"
            f'<div class="square {"" if amount else "empty"}">{icon(category.name, fill)}'
            f'<div class="name">{escape(category.display)}</div>'
            f'<div class="amount">{money(amount) if amount else "–"}</div>{average}</div>'
        )
        if amount:
            st.button(
                "פירוט", key=f"details-{number}", on_click=open_breakdown,
                args=(category.name, kind),
            )  # fmt: skip


def show_squares(table: pd.DataFrame, direction: str, whole_year: bool) -> None:
    """One square per category, regular ones first and then one-off ones.

    table comes from category_table().
    """
    rows = {
        (row["kind"], row["category"]): row
        for _, row in table[table["detail"] == ""].iterrows()
    }
    for k, kind in enumerate(KINDS):
        total = sum(row["period"] for key, row in rows.items() if key[0] == kind)
        st.html(f'<div class="section"><h2>{kind}</h2>{money(total)}</div>')
        with st.container(key=f"squares-{k}"):
            for i, category in enumerate(CATEGORIES):
                row = rows.get((kind, category.name))
                if category.direction == direction and (category.kind == kind or row is not None):
                    _square(f"{k}-{i}", category, kind, row, whole_year)

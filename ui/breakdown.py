"""The window that opens from a category square."""

from html import escape

import pandas as pd
import streamlit as st

from budget.schema import CATEGORY_BY_NAME, INCOME, PARTNER_A, PARTNER_B
from ui.charts import picked_month, year_bars
from ui.format import MONTHS, money
from ui.icons import icon
from ui.period import go_to_month
from ui.theme import PART_COLORS, category_colors


def open_breakdown(category: str, kind: str) -> None:
    st.session_state.breakdown = (category, kind)


def _close() -> None:
    st.session_state.breakdown = None


def _pick(chart_key: str, year: int) -> None:
    month = picked_month(chart_key)
    if month:
        go_to_month(year, month)
        st.session_state.redraw = True


def _lines(rows: pd.DataFrame, whole_year: bool) -> str:
    """Each transaction, or each month's total when the whole year is shown."""
    if whole_year:
        lines = [
            (MONTHS[month - 1], "", money(value))
            for month, value in rows.groupby("month")["value"].sum().items()
        ]
    else:
        lines = [
            (f'<span class="num">{row.date.day}.{row.date.month}</span>',
             escape(row.description), money(row.value, exact=True))
            for row in rows.itertuples()
        ]  # fmt: skip
    return '<div class="lines">' + "".join(
        f'<div><span class="when">{when}</span><span>{what}</span>{amount}</div>'
        for when, what, amount in lines
    ) + "</div>"  # fmt: skip


def _parts(rows: pd.DataFrame, category: str, whole_year: bool) -> str:
    """Expenses open by sub-category and income by partner."""
    known = CATEGORY_BY_NAME[category]
    by_owner = known.direction == INCOME
    column = "owner" if by_owner else "subcategory"
    names = (PARTNER_A, PARTNER_B) if by_owner else known.subcategories
    groups = [(name, rows[rows[column] == name]) for name in names]
    groups = [(name, group) for name, group in groups if len(group)]
    html = ""
    for i, (name, group) in enumerate(groups):
        is_open = "open" if i == 0 and not (whole_year and len(groups) > 1) else ""
        html += (
            f'<details class="part" {is_open}><summary>'
            f'{icon("user-circle" if by_owner else name, PART_COLORS[i % len(PART_COLORS)])}<span>{escape(name)}</span>'
            f"{money(group['value'].sum())}</summary>{_lines(group, whole_year)}</details>"
        )
    rest = rows[~rows[column].isin(names)]
    if len(rest):
        html += f'<div class="part">{_lines(rest, whole_year)}</div>'
    return html


def _content(category: str, kind: str) -> None:
    if st.session_state.pop("redraw", False):
        st.rerun()  # another month was picked, so the screen behind changes too
    period = st.session_state.period
    rows = st.session_state.transactions
    rows = rows[
        (rows["year"] == period.year) & (rows["category"] == category) & (rows["kind"] == kind)
    ]
    shown = rows if period.month is None else rows[rows["month"] == period.month]
    by_month = rows.groupby("month")["value"].sum().reindex(range(1, 13), fill_value=0.0)
    months = st.session_state.totals.query("year == @period.year")["month"].nunique()

    back, fill = category_colors(category)
    picture = "car-profile" if category == "דלק ותחבורה" else category
    st.html(
        f'<div class="window-head" style="background:{back}">{icon(picture, fill)}<div>'
        f"<h3>{escape(CATEGORY_BY_NAME[category].display)}</h3>"
        f'{money(shown["value"].sum(), "amount")}</div></div>'
    )
    st.html(f'<div class="parts">{_parts(shown, category, period.month is None)}</div>')
    with st.container(key="window-year"):
        st.html(
            f'<div class="year-line"><span>ממוצע לחודש {money(by_month.sum() / months, "strong")}</span>'
            f'<span>סה״כ השנה {money(by_month.sum(), "strong")}</span></div>'
        )
        key = f"bars-{period.year}-{period.month}"
        st.altair_chart(
            year_bars(by_month, period.month), theme=None, key=key,
            on_select=lambda: _pick(key, period.year), selection_mode="month",
        )  # fmt: skip


def show_breakdown() -> None:
    """Draws the window when a square was clicked. Call once per run."""
    chosen = st.session_state.get("breakdown")
    if chosen:
        title = CATEGORY_BY_NAME[chosen[0]].display
        st.dialog(title, width="medium", on_dismiss=_close)(_content)(*chosen)

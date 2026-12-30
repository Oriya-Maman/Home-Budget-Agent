from html import escape

import streamlit as st

from budget import figures
from budget.figures import REST
from budget.schema import CATEGORY_BY_NAME
from ui.cards import show_header
from ui.charts import expense_pie, income_expense_chart, picked_month, slice_colors
from ui.format import money
from ui.icons import icon
from ui.period import go_to_month
from ui.theme import EXPENSE_COLOR, INCOME_COLOR

totals, period = st.session_state.totals, st.session_state.period

balance = figures.left_for_savings(totals, period.year, period.month)
current = figures.current_balance(totals, period.year, period.month)
year = figures.year_figures(totals, period.year)

show_header(
    "יתרה שנתית" if period.month is None else "יתרה חודשית",
    balance.total, "piggy-bank",
    ("יתרה שוטפת", current.total, "הכנסות שוטפות פחות הוצאות שוטפות"),
)  # fmt: skip

cards = (
    ("trend-up", "#A9B65A", "הכנסה ממוצעת", year.average_income),
    ("trend-down", "#DD6B45", "הוצאה ממוצעת", year.average_expense),
    ("calendar-star", "#FFC233", "חד-פעמי השנה", year.non_cash_flow_expense),
)
st.html(
    '<div class="cards">'
    + "".join(
        f'<div class="card">{icon(picture, color)}'
        f'<div class="label">{label}</div>{money(value, "amount")}</div>'
        for picture, color, label, value in cards
    )
    + "</div>"
)

chart_key = f"months-{period.year}-{period.month}"


def _show_clicked_month() -> None:
    month = picked_month(chart_key)
    if month:
        go_to_month(period.year, month)


with st.container(key="chart-months"):
    st.html(
        f"""
        <div class="chart-head"><h2>הכנסות מול הוצאות</h2>
          <span class="legend"><span><i style="background:{INCOME_COLOR}"></i>הכנסות</span>
          <span><i style="background:{EXPENSE_COLOR}"></i>הוצאות</span></span></div>
        """
    )
    by_month = figures.income_and_expense_by_month(totals, period.year)
    st.altair_chart(
        income_expense_chart(by_month, period.month), theme=None, key=chart_key,
        on_select=_show_clicked_month, selection_mode="month",
    )  # fmt: skip


def _slice_name(name: str) -> str:
    return name if name == REST else CATEGORY_BY_NAME[name].display


with st.container(key="chart-slices"):
    st.html('<div class="chart-head"><h2>חלוקת ההוצאות</h2></div>')
    slices = figures.expense_slices(totals, period.year, period.month)
    colors = slice_colors(slices)
    names, pie = st.columns(2, vertical_alignment="center")
    pie.altair_chart(expense_pie(slices, colors), theme=None)
    names.html(
        '<div class="slices">'
        + "".join(
            f'<div><i style="background:{color}"></i>{icon(row.name, color)}'
            f"<span>{escape(_slice_name(row.name))}</span>"
            f'<span class="num share">{row.share:.0%}</span>{money(row.amount, "strong")}</div>'
            for color, row in zip(colors, slices.itertuples(index=False))
        )
        + "</div>"
    )

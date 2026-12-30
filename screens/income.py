import streamlit as st

from budget.figures import category_table
from budget.schema import INCOME, PARTNER_A, PARTNER_B
from ui.cards import show_header, show_squares
from ui.category_sheet import show_year_table
from ui.format import money
from ui.icons import icon
from ui.theme import PARTNER_COLORS

totals, period = st.session_state.totals, st.session_state.period
whole_year = period.month is None

table = category_table(totals, INCOME, period.year, period.month, "owner")
whole = table[table["detail"] == ""]
notes = [("ממוצע לחודש", whole["average"].sum())] if whole_year else []

show_header("הכנסות", whole["period"].sum(), "wallet", *notes)
st.html(
    '<div class="partners">'
    + "".join(
        f'<div class="card">{icon("user-circle", color)}'
        f'<div>{partner}{money(whole[partner].sum(), "amount")}</div></div>'
        for partner, color in zip((PARTNER_A, PARTNER_B), PARTNER_COLORS)
    )
    + "</div>"
)
show_squares(table, INCOME, whole_year)
if whole_year and st.toggle("כל החודשים בטבלה", key="year-table"):
    show_year_table(table, "סה״כ הכנסות")

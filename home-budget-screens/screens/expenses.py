import streamlit as st

from budget.figures import category_table
from budget.schema import EXPENSE
from ui.cards import show_header, show_squares
from ui.category_sheet import show_year_table

totals, period = st.session_state.totals, st.session_state.period
whole_year = period.month is None

table = category_table(totals, EXPENSE, period.year, period.month, "subcategory")
whole = table[table["detail"] == ""]
notes = [("ממוצע לחודש", whole["average"].sum())] if whole_year else []

show_header("הוצאות", whole["period"].sum(), "basket", *notes)
show_squares(table, EXPENSE, whole_year)
if whole_year and st.toggle("כל החודשים בטבלה", key="year-table"):
    show_year_table(table, "סה״כ הוצאות")

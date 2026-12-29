import streamlit as st

from budget.figures import category_table
from budget.schema import EXPENSE
from ui.category_sheet import show_category_sheet

totals, period = st.session_state.totals, st.session_state.period

columns = {"average": "ממוצע חודשי", "year_total": "סה״כ שנתי"}
if period.month is not None:
    columns = {"period": period.name, **columns}

show_category_sheet(
    category_table(totals, EXPENSE, period.year, period.month), columns, "סה״כ הוצאות"
)

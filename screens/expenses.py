import streamlit as st

from budget.figures import category_table
from budget.schema import EXPENSE
from ui.category_sheet import SUMMARY_COLUMNS, YEAR_COLUMNS, show_category_sheet

totals, period = st.session_state.totals, st.session_state.period

if period.month is None:
    columns = YEAR_COLUMNS
else:
    columns = {"period": "סך הכל חודשי", **SUMMARY_COLUMNS}

show_category_sheet(
    category_table(totals, EXPENSE, period.year, period.month, "subcategory"),
    columns,
    "סה״כ הוצאות",
)

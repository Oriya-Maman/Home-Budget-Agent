import streamlit as st

from budget.figures import category_table
from budget.schema import INCOME, JOINT, PARTNER_A, PARTNER_B
from ui.category_sheet import SUMMARY_COLUMNS, YEAR_COLUMNS, show_category_sheet

totals, period = st.session_state.totals, st.session_state.period
table = category_table(totals, INCOME, period.year, period.month, "owner")

if period.month is None:
    # Clicking a category opens a row for each partner.
    columns = YEAR_COLUMNS
else:
    # The partners already have columns of their own here.
    table = table[table["detail"] == ""]
    owners = [PARTNER_A, PARTNER_B] + ([JOINT] if table[JOINT].any() else [])
    columns = {
        **{owner: owner for owner in owners},
        "period": "סך הכל חודשי",
        **SUMMARY_COLUMNS,
    }

show_category_sheet(table, columns, "סה״כ הכנסות")

import streamlit as st

from budget.figures import category_table
from budget.schema import INCOME, JOINT, OWNERS
from ui.category_sheet import show_category_sheet

totals, period = st.session_state.totals, st.session_state.period
table = category_table(totals, INCOME, period.year, period.month)

# Both partners always have a column. "Joint" appears only when it is used.
for owner in OWNERS:
    if owner != JOINT and owner not in table:
        table[owner] = 0.0
columns = {owner: owner for owner in OWNERS if owner in table}
if period.month is not None:
    columns["period"] = period.name
columns |= {"average": "ממוצע חודשי", "year_total": "סה״כ שנתי"}

show_category_sheet(table, columns, "סה״כ הכנסות")

"""Entry point: streamlit run app.py"""

import streamlit as st

from budget.preview import monthly_totals
from ui.agent_panel import show_agent_panel
from ui.period import pick_period
from ui.theme import apply_theme

st.set_page_config(page_title="תקציב הבית", page_icon=":material/home:", layout="wide")
apply_theme()

pages = [
    st.Page("screens/expenses.py", title="הוצאות", url_path="expenses"),
    st.Page("screens/income.py", title="הכנסות", url_path="income"),
    st.Page("screens/dashboard.py", title="דשבורד", default=True),
]
page = st.navigation(pages, position="hidden")

# Streamlit's own menu moves into the side panel on phones, so the links to the
# three screens are drawn here instead.
with st.container(horizontal=True, key="screens"):
    for link in pages:
        st.page_link(link, width="content")

st.session_state.totals = monthly_totals()
st.session_state.period = pick_period(page.title, st.session_state.totals)
page.run()
show_agent_panel()

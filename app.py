"""Entry point: streamlit run app.py"""

import streamlit as st

from budget.review import apply_decisions, waiting_for_review
from budget.saved import load_saved
from budget.transactions import load_transactions, monthly_totals
from ui.agent_panel import open_agent_panel, show_agent_panel
from ui.breakdown import show_breakdown
from ui.period import pick_period
from ui.theme import apply_theme, mark_top_bar

st.set_page_config(
    page_title="תקציב הבית",
    page_icon=":material/home:",
    layout="wide",
    initial_sidebar_state="collapsed",
)
apply_theme()

state = st.session_state
for name, empty in {"put_off": [], "chat": [], "breakdown": None}.items():
    state.setdefault(name, empty)

pages = {
    "expenses": st.Page("screens/expenses.py", title="הוצאות", url_path="expenses", default=True),
    "income": st.Page("screens/income.py", title="הכנסות", url_path="income"),
    "dashboard": st.Page("screens/dashboard.py", title="דשבורד", url_path="dashboard"),
}
page = st.navigation(list(pages.values()), position="hidden")

state.transactions = apply_decisions(st.cache_data(load_transactions)(), load_saved().decisions)
state.totals = monthly_totals(state.transactions)

# Streamlit's own menu moves into the side panel on phones, so the links to the
# three screens are drawn here instead.
with st.container(horizontal=True, key="top"):
    with st.container(horizontal=True, key="screens", width="content"):
        for name, link in pages.items():
            with st.container(key=f"screen-{name}", width="content"):
                st.page_link(link)
    state.period = pick_period(state.totals)

state.waiting = waiting_for_review(state.transactions, state.period.year, state.period.month)
mark_top_bar(
    current=next(name for name, link in pages.items() if link == page),
    waiting=len(state.waiting),
)
page.run()
show_agent_panel()
if state.pop("open_agent", False):
    open_agent_panel()
show_breakdown()
if message := state.pop("message", None):
    st.toast(message)

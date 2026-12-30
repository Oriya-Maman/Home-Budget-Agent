"""The month/year switch and the date picker at the top of every screen."""

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from ui.format import MONTHS

MONTH_VIEW, YEAR_VIEW = "חודש", "שנה"


@dataclass(frozen=True)
class Period:
    year: int
    month: int | None  # None is the whole year


def _month_name(chosen: tuple[int, int]) -> str:
    year, month = chosen
    return f"{MONTHS[month - 1]} {year}"


def go_to_month(year: int, month: int) -> None:
    """Show this month. Only for callbacks, which run before the picker is drawn."""
    st.session_state.view = MONTH_VIEW
    st.session_state.month = (year, month)


def pick_period(totals: pd.DataFrame) -> Period:
    # Streamlit forgets a picker that is not drawn, and the month picker is
    # hidden in the yearly view. Writing the value back keeps the choice.
    if "month" in st.session_state:
        st.session_state.month = st.session_state.month
    st.session_state.setdefault("view", MONTH_VIEW)

    months = sorted(set(zip(totals["year"].tolist(), totals["month"].tolist())))
    with st.container(horizontal=True, key="period", width="content"):
        view = st.segmented_control(
            "תצוגה", [YEAR_VIEW, MONTH_VIEW], required=True, key="view",
            label_visibility="collapsed",
        )  # fmt: skip
        if view == YEAR_VIEW:
            years = sorted({year for year, _ in months}, reverse=True)
            year = st.selectbox(
                "שנה", years, key="year", width=165, label_visibility="collapsed"
            )
            return Period(year, None)
        if st.session_state.get("month") not in months:
            st.session_state.month = months[-1]
        chosen = st.selectbox(
            "חודש", months, format_func=_month_name, key="month", width=165,
            label_visibility="collapsed",
        )  # fmt: skip
    return Period(*chosen)

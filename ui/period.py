"""The month/year switch and the date pickers at the top of every screen."""

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from ui.format import MONTHS

_MONTH, _YEAR = "חודש", "שנה"


@dataclass(frozen=True)
class Period:
    year: int
    month: int | None  # None is the whole year

    @property
    def name(self) -> str:
        return str(self.year) if self.month is None else f"{MONTHS[self.month - 1]} {self.year}"


def pick_period(title: str, totals: pd.DataFrame) -> Period:
    # Streamlit forgets a picker that is not drawn, and the month picker is
    # hidden in the yearly view. Writing the value back keeps the choice.
    if "month" in st.session_state:
        st.session_state.month = st.session_state.month

    with st.container(horizontal=True, vertical_alignment="bottom"):
        st.html(
            f'<div class="page-title">{title}</div>'
            '<div class="sample">המספרים כרגע הם דוגמה לעיצוב בלבד</div>',
            width="stretch",
        )
        view = st.segmented_control(
            "תצוגה", [_YEAR, _MONTH], default=_MONTH, required=True, key="view",
            label_visibility="collapsed",
        )  # fmt: skip
        # The months depend on the year, but the month is shown first.
        month_slot = st.container(width=140) if view == _MONTH else None
        year = st.container(width=100).selectbox(
            "שנה", sorted(totals["year"].unique().tolist(), reverse=True), key="year"
        )
    if month_slot is None:
        return Period(int(year), None)
    months = sorted(totals.loc[totals["year"] == year, "month"].unique().tolist())
    if st.session_state.get("month") not in months:
        st.session_state.month = months[-1]
    month = month_slot.selectbox(
        "חודש", months, format_func=lambda m: MONTHS[m - 1], key="month"
    )
    return Period(int(year), int(month))

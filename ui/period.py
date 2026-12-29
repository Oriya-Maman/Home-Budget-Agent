"""The year and month pickers at the top of every screen."""

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from ui.format import MONTHS

_WHOLE_YEAR = 0


@dataclass(frozen=True)
class Period:
    year: int
    month: int | None

    @property
    def name(self) -> str:
        return str(self.year) if self.month is None else f"{MONTHS[self.month - 1]} {self.year}"


def pick_period(title: str, totals: pd.DataFrame) -> Period:
    # Month sits before year on screen, but the months depend on the year.
    row = st.container(horizontal=True, vertical_alignment="bottom")
    with row:
        st.html(
            f'<div class="page-title">{title}</div>'
            '<div class="sample">המספרים כרגע הם דוגמה לעיצוב בלבד</div>',
            width="stretch",
        )
        month_slot = st.container(width=150)
        year_slot = st.container(width=110)
    years = sorted(totals["year"].unique().tolist(), reverse=True)
    year = year_slot.selectbox("שנה", years, key="year")
    available = sorted(totals.loc[totals["year"] == year, "month"].unique().tolist())
    month = month_slot.selectbox(
        "חודש",
        [_WHOLE_YEAR, *available],
        index=len(available),
        format_func=lambda m: MONTHS[m - 1] if m else "כל השנה",
        key="month",
    )
    return Period(int(year), int(month) or None)

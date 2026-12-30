"""The charts. All of them read right to left."""

import altair as alt
import pandas as pd
import streamlit as st

from budget.figures import REST
from budget.schema import EXPENSE, INCOME
from ui.format import MONTHS, shekels
from ui.theme import (
    ACCENT,
    DARK_SLICES,
    EXPENSE_COLOR,
    INCOME_COLOR,
    INK,
    LINE,
    MUTED,
    REST_COLOR,
    SLICE_COLORS,
    SLICE_OF,
    SOFT_BAR,
)  # fmt: skip


def _style(chart: alt.LayerChart | alt.Chart) -> alt.LayerChart | alt.Chart:
    return (
        chart.configure(font="Rubik", background="#ffffff")
        .configure_view(stroke=None)
        .configure_axis(
            labelColor=MUTED, labelFontSize=13, title=None, domain=False, ticks=False,
            gridColor=LINE, labelPadding=8,
        )  # fmt: skip
    )


def _month_axis(
    chosen_month: int | None, field: str, names: list[str], label: str = "datum.value"
) -> alt.X:
    """January on the right. The chosen month's name is bold."""
    bold = names[chosen_month - 1] if chosen_month else ""
    return alt.X(
        f"{field}:N",
        sort=names[::-1],
        axis=alt.Axis(
            labelAngle=0, labelOverlap=False, labelExpr=label,
            labelFontWeight=alt.condition(f"datum.value == '{bold}'", alt.value("bold"), alt.value("normal")),
            labelColor=alt.condition(f"datum.value == '{bold}'", alt.value(INK), alt.value(MUTED)),
        ),
        scale=alt.Scale(paddingInner=0.3),
    )  # fmt: skip


def _month_click() -> alt.Parameter:
    return alt.selection_point(name="month", fields=["month"], on="click", empty=False)


def picked_month(chart_key: str) -> int | None:
    """The month whose bar was clicked in this chart."""
    points = st.session_state[chart_key]["selection"].get("month") or []
    return int(points[0]["month"]) if points else None


def income_expense_chart(by_month: pd.DataFrame, chosen_month: int | None) -> alt.Chart:
    """Income next to expenses for each month."""
    data = by_month.assign(
        name=[MONTHS[month - 1] for month in by_month["month"]],
        text=[shekels(amount) for amount in by_month["amount"]],
    )
    names = list(MONTHS)
    # A phone has no room for the names, so it shows the month's number.
    label = f"containerSize()[0] < 520 ? indexof({names}, datum.value) + 1 : datum.value"
    chart = (
        alt.Chart(data)
        .mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5, cursor="pointer")
        .encode(
            x=_month_axis(chosen_month, "name", names, label),
            xOffset=alt.XOffset(
                "direction:N", sort=[EXPENSE, INCOME], scale=alt.Scale(paddingInner=0.08)
            ),
            y=alt.Y("amount:Q", axis=alt.Axis(orient="right", format=",.0f", tickCount=3)),
            color=alt.Color(
                "direction:N",
                scale=alt.Scale(domain=[INCOME, EXPENSE], range=[INCOME_COLOR, EXPENSE_COLOR]),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("name:N", title="חודש"),
                alt.Tooltip("direction:N", title="סוג"),
                alt.Tooltip("text:N", title="סכום"),
            ],
        )
        .add_params(_month_click())
        .properties(height=260)
    )
    return _style(chart)


def year_bars(by_month: pd.Series, chosen_month: int | None) -> alt.Chart:
    """One category's twelve months. The index of by_month is the month."""
    data = pd.DataFrame(
        {
            "month": by_month.index,
            "number": by_month.index.astype(str),
            "name": MONTHS,
            "amount": by_month.clip(lower=0).to_numpy(),
            "text": [shekels(amount) for amount in by_month],
            "color": [ACCENT if m == chosen_month else SOFT_BAR for m in by_month.index],
        }
    )
    chart = (
        alt.Chart(data)
        .mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5, cursor="pointer")
        .encode(
            x=_month_axis(chosen_month, "number", data["number"].tolist()),
            y=alt.Y("amount:Q", axis=None),
            color=alt.Color("color:N", scale=None),
            tooltip=[alt.Tooltip("name:N", title="חודש"), alt.Tooltip("text:N", title="סכום")],
        )
        .add_params(_month_click())
        .properties(height=120)
    )
    return _style(chart)


def slice_colors(slices: pd.DataFrame) -> list[str]:
    """A category keeps its color from month to month. The rest is always beige."""
    taken = {SLICE_OF[name] for name in slices["name"] if name in SLICE_OF}
    free = [color for color in SLICE_COLORS if color not in taken]
    return [
        REST_COLOR if name == REST else SLICE_OF.get(name) or free.pop(0)
        for name in slices["name"]
    ]


def expense_pie(slices: pd.DataFrame, colors: list[str]) -> alt.LayerChart:
    """The names are in the list beside the pie, in the same order."""
    data = slices.assign(
        order=range(len(slices)),
        color=colors,
        ink=["#ffffff" if color in DARK_SLICES else INK for color in colors],
        # A thin slice has no room for text. Its share is in the list.
        text=[f"{share:.0%}" if share >= 0.045 else "" for share in slices["share"]],
        percent=[f"{share:.1%}" for share in slices["share"]],
        money=[shekels(amount) for amount in slices["amount"]],
    )
    base = alt.Chart(data).encode(
        theta=alt.Theta("amount:Q", stack=True),
        order=alt.Order("order:Q"),
        tooltip=[
            alt.Tooltip("members:N", title="קטגוריה"),
            alt.Tooltip("money:N", title="סכום"),
            alt.Tooltip("percent:N", title="מכלל ההוצאות"),
        ],
    )
    pie = base.mark_arc(outerRadius=135, stroke="#ffffff", strokeWidth=2).encode(
        color=alt.Color("color:N", scale=None)
    )
    labels = base.mark_text(radius=102, fontSize=14, fontWeight=600).encode(
        text="text:N", color=alt.Color("ink:N", scale=None)
    )
    return _style((pie + labels).properties(height=290))

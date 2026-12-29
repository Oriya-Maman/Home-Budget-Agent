"""The two dashboard charts. Both read right to left."""

import altair as alt
import pandas as pd

from budget.figures import REST
from budget.schema import EXPENSE, INCOME
from ui.format import MONTHS, shekels
from ui.theme import (
    DARK_SLICES, EXPENSE_COLOR, INCOME_COLOR, INK, LINE, MUTED, REST_COLOR, SLICE_COLORS,
)  # fmt: skip


def _style(chart: alt.LayerChart | alt.Chart) -> alt.LayerChart | alt.Chart:
    return (
        chart.configure(font="Assistant", background="#ffffff")
        .configure_view(stroke=None)
        .configure_axis(
            labelColor=INK, labelFontSize=14, title=None, domain=False, ticks=False,
            gridColor=LINE, labelPadding=8,
        )  # fmt: skip
    )


def slice_colors(slices: pd.DataFrame) -> list[str]:
    """One color per slice, largest first. "The rest" is always the same one."""
    colors = list(SLICE_COLORS[: len(slices)])
    if len(slices) and slices["name"].iloc[-1] == REST:
        colors[-1] = REST_COLOR
    return colors


def expense_pie(slices: pd.DataFrame) -> alt.LayerChart:
    """The names are in the list beside the pie, in the same order."""
    colors = slice_colors(slices)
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
    pie = base.mark_arc(outerRadius=145, stroke="#ffffff", strokeWidth=2).encode(
        color=alt.Color("color:N", scale=None)
    )
    labels = base.mark_text(radius=112, fontSize=14).encode(
        text="text:N", color=alt.Color("ink:N", scale=None)
    )
    return _style((pie + labels).properties(height=310))


def income_expense_chart(by_month: pd.DataFrame, chosen_month: int | None) -> alt.Chart:
    """Income next to expenses for each month. A chosen month stands out."""
    data = by_month.assign(
        name=[MONTHS[month - 1] for month in by_month["month"]],
        text=[shekels(amount) for amount in by_month["amount"]],
        chosen=(by_month["month"] == chosen_month) | (chosen_month is None),
    )
    chart = (
        alt.Chart(data)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X(
                "name:N",
                sort=list(reversed(MONTHS)),
                axis=alt.Axis(labelAngle=0, labelOverlap=True),
                scale=alt.Scale(paddingInner=0.3),
            ),
            xOffset=alt.XOffset(
                "direction:N", sort=[EXPENSE, INCOME], scale=alt.Scale(paddingInner=0.12)
            ),
            y=alt.Y(
                "amount:Q",
                axis=alt.Axis(orient="right", format=",.0f", tickCount=5, labelColor=MUTED),
            ),
            color=alt.Color(
                "direction:N",
                scale=alt.Scale(domain=[INCOME, EXPENSE], range=[INCOME_COLOR, EXPENSE_COLOR]),
                legend=None,
            ),
            opacity=alt.condition("datum.chosen", alt.value(1), alt.value(0.35)),
            tooltip=[
                alt.Tooltip("name:N", title="חודש"),
                alt.Tooltip("direction:N", title="סוג"),
                alt.Tooltip("text:N", title="סכום"),
            ],
        )
        .properties(height=300)
    )
    return _style(chart)

"""The two dashboard charts. Both read right to left."""

import altair as alt
import pandas as pd

from budget.schema import EXPENSE, INCOME
from ui.format import MONTHS, shekels
from ui.theme import EXPENSE_COLOR, INCOME_COLOR, INK, LINE, MUTED


def _style(chart: alt.LayerChart | alt.Chart) -> alt.LayerChart | alt.Chart:
    return (
        chart.configure(font="Assistant", background="#ffffff")
        .configure_view(stroke=None)
        .configure_axis(
            labelColor=INK, labelFontSize=14, title=None, domain=False, ticks=False,
            gridColor=LINE, labelPadding=8,
        )  # fmt: skip
    )


def expense_share_chart(shares: pd.DataFrame) -> alt.LayerChart:
    data = shares.assign(
        percent=[f"{share:.1%}" for share in shares["share"]],
        amount=[shekels(amount) for amount in shares["period"]],
    )
    base = alt.Chart(data).encode(
        y=alt.Y("category:N", sort=None, axis=alt.Axis(orient="right", labelLimit=170)),
        x=alt.X(
            "share:Q",
            axis=None,
            scale=alt.Scale(reverse=True, domain=[0, float(shares["share"].max()) * 1.12]),
        ),
        tooltip=[
            alt.Tooltip("category:N", title="קטגוריה"),
            alt.Tooltip("amount:N", title="סכום"),
            alt.Tooltip("percent:N", title="מכלל ההוצאות"),
        ],
    )
    bars = base.mark_bar(
        color=EXPENSE_COLOR, size=16, cornerRadiusTopLeft=4, cornerRadiusBottomLeft=4
    )
    labels = base.mark_text(align="right", dx=-6, color=INK, fontSize=14).encode(
        text="percent:N"
    )
    return _style((bars + labels).properties(height=alt.Step(30)))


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

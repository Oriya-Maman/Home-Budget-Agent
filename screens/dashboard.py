import streamlit as st

from budget import figures
from budget.figures import Balance
from ui.charts import expense_pie, income_expense_chart, slice_colors
from ui.format import number, shekels
from ui.theme import EXPENSE_COLOR, INCOME_COLOR

totals, period = st.session_state.totals, st.session_state.period
whole_year = period.month is None


def money(amount: float, css: str) -> str:
    negative = " neg" if round(amount) < 0 else ""
    return f'<span class="num {css}{negative}">{shekels(amount)}</span>'


def average(balance: Balance) -> str:
    if not whole_year:
        return ""
    return f'<span class="soft">ממוצע לחודש {money(balance.monthly_average, "strong")}</span>'


savings = figures.left_for_savings(totals, period.year, period.month)
current = figures.current_balance(totals, period.year, period.month)
year = figures.year_figures(totals, period.year)

tiles = (
    ("ממוצע הכנסה חודשי", year.average_income),
    ("ממוצע הוצאה חודשי", year.average_expense),
    (f"הוצאות לא תזרימיות ב־{period.year}", year.non_cash_flow_expense),
    ("חיסכון חודשי להוצאות גדולות", year.monthly_set_aside),
)

st.html(
    f"""
    <div class="savings">
      <div class="label">נותר לחיסכון, {period.name}</div>
      <div class="main">{money(savings.total, "big")}{average(savings)}</div>
      <div class="second"><span>יתרה שוטפת, תזרימי בלבד</span>
        {money(current.total, "value")}{average(current)}</div>
    </div>
    """
)
st.html(
    '<div class="tiles">'
    + "".join(
        f'<div class="tile"><span class="label">{label}</span>{money(value, "value")}</div>'
        for label, value in tiles
    )
    + "</div>"
)

with st.container(border=True, key="chart-months"):
    st.html(
        f"""
        <div class="chart-head"><span class="chart-title">הכנסות מול הוצאות, {period.year}</span>
          <span class="legend"><span><i style="background:{INCOME_COLOR}"></i>הכנסות</span>
          <span><i style="background:{EXPENSE_COLOR}"></i>הוצאות</span></span></div>
        """
    )
    by_month = figures.income_and_expense_by_month(totals, period.year)
    st.altair_chart(income_expense_chart(by_month, period.month), theme=None)

with st.container(border=True, key="chart-slices"):
    st.html(
        f'<div class="chart-title">חלוקת ההוצאות, {period.name}</div>'
    )
    slices = figures.expense_slices(totals, period.year, period.month)
    names, pie = st.columns(2, vertical_alignment="center")
    pie.altair_chart(expense_pie(slices), theme=None)
    names.html(
        '<div class="slices">'
        + "".join(
            f'<div><i style="background:{color}"></i><span>{row.name}</span>'
            f'<span class="num">{number(row.amount)}</span>'
            f'<span class="num strong">{row.share:.0%}</span></div>'
            for color, row in zip(slice_colors(slices), slices.itertuples(index=False))
        )
        + "</div>"
    )

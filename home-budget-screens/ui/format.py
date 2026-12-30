"""Hebrew names and number formats used on the screens."""

MONTHS = (
    "ינואר", "פברואר", "מרץ", "אפריל", "מאי", "יוני",
    "יולי", "אוגוסט", "ספטמבר", "אוקטובר", "נובמבר", "דצמבר",
)  # fmt: skip


def number(amount: float) -> str:
    rounded = round(amount)
    return f"{rounded:,}" if rounded else "–"


def shekels(amount: float, exact: bool = False) -> str:
    """Whole shekels. With exact, the agorot too when there are any."""
    sign = "-" if round(amount, 2 if exact else 0) < 0 else ""
    decimals = 2 if exact and round(amount % 1, 2) else 0
    return f"{sign}₪{abs(amount):,.{decimals}f}"


def money(amount: float, css: str = "", exact: bool = False) -> str:
    """The amount as HTML that stays left to right inside Hebrew text."""
    return f'<span class="num {css}">{shekels(amount, exact)}</span>'

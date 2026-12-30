"""Hebrew names and number formats used on the screens."""

MONTHS = (
    "ינואר", "פברואר", "מרץ", "אפריל", "מאי", "יוני",
    "יולי", "אוגוסט", "ספטמבר", "אוקטובר", "נובמבר", "דצמבר",
)  # fmt: skip


def number(amount: float) -> str:
    rounded = round(amount)
    return f"{rounded:,}" if rounded else "–"


def shekels(amount: float) -> str:
    rounded = round(amount)
    return f"{'-' if rounded < 0 else ''}₪{abs(rounded):,}"

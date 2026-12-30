"""The columns and categories the whole project relies on.

This is the single source of truth. docs/data-contract.md explains it in
Hebrew, and tests/test_schema.py fails if the two stop matching.
"""

from dataclasses import dataclass

INCOME = "הכנסה"
EXPENSE = "הוצאה"

CASH_FLOW = "שוטף"
NON_CASH_FLOW = "חד-פעמי"
KINDS = (CASH_FLOW, NON_CASH_FLOW)

# Made-up names. The screens and the data files show them as they are here.
PARTNER_A = "נועה"
PARTNER_B = "יואב"
JOINT = "משותף"
OWNERS = (PARTNER_A, PARTNER_B, JOINT)

SOURCES = ("בנק", "אשראי", "ביט/פייבוקס", "מסמכים")

STATUS_OK = "תקין"
STATUS_REVIEW = "לבדיקה"
STATUS_APPROVED = "אושר"
STATUSES = (STATUS_OK, STATUS_REVIEW, STATUS_APPROVED)

# A one-off expense above this amount (NIS) in a cash-flow category is
# flagged so the user can say whether it is really non-cash-flow.
ONE_OFF_THRESHOLD = 1000

# A supermarket purchase of this amount (NIS) or more is a large one.
LARGE_GROCERIES_FROM = 400
LARGE_GROCERIES = "קניות גדולות"
SMALL_GROCERIES = "השלמות"

# Column name in the files -> Hebrew name.
TRANSACTION_COLUMNS = {
    "id": "מספר מזהה",
    "date": "תאריך",
    "description": "תיאור",
    "amount": "סכום",
    "source": "מקור",
    "category": "קטגוריה",
    "subcategory": "פירוט קטגוריה",
    "kind": "סוג",
    "owner": "שייך ל",
    "status": "סטטוס",
    "note": "הערה",
}

DOCUMENT_COLUMNS = {
    "id": "מספר מזהה",
    "date": "תאריך",
    "doc_type": "סוג מסמך",
    "owner": "שייך ל",
    "issuer": "ממי",
    "amount": "סכום",
    "details": "פירוט",
}


@dataclass(frozen=True)
class Category:
    name: str  # the value stored in the files, unique
    direction: str
    kind: str
    subcategories: tuple[str, ...] = ()
    label: str = ""  # shorter name for the screen, when it differs

    @property
    def display(self) -> str:
        return self.label or self.name


# To add, rename or remove a category or a sub-category, edit this list and
# docs/data-contract.md. The screens follow the order here.
CATEGORIES = (
    Category("משכורת", INCOME, CASH_FLOW),
    Category("העברה מהעסק", INCOME, CASH_FLOW),
    Category("מענקים", INCOME, NON_CASH_FLOW),
    Category("מלגות", INCOME, NON_CASH_FLOW),
    Category("מתנות", INCOME, NON_CASH_FLOW),
    Category("הכנסה אחרת", INCOME, NON_CASH_FLOW, label="אחר"),
    Category("דיור", EXPENSE, CASH_FLOW, ("שכר דירה", "ועד בית")),
    Category(
        "חשבונות", EXPENSE, CASH_FLOW,
        ("ארנונה", "חשמל", "מים", "גז", "מיסי יישוב", "מיסי ביטחון"),
    ),
    Category("סופר", EXPENSE, CASH_FLOW, (LARGE_GROCERIES, SMALL_GROCERIES)),
    Category(
        "דלק ותחבורה", EXPENSE, CASH_FLOW,
        ("דלק", "תחבורה ציבורית", "חניות", "כביש 6", "טיפולים שוטפים"),
    ),
    Category(
        "ביטוחים ובריאות", EXPENSE, CASH_FLOW,
        ("ביטוח רכב", "קופת חולים", "ביטוח לאומי", "פארם ותרופות"),
    ),
    Category("לימודים", EXPENSE, CASH_FLOW, ("שכר לימוד", "ציוד לימודי")),
    Category(
        "תקשורת ומנויים", EXPENSE, CASH_FLOW,
        ("אינטרנט", "סלולר", "מנויים דיגיטליים", "אחסון בענן"),
    ),
    Category("ביגוד וטיפוח", EXPENSE, CASH_FLOW, ("בגדים", "תספורת", "טיפוח")),
    Category("אוכל בחוץ", EXPENSE, CASH_FLOW, ("מסעדות", "אוכל בדרכים")),
    Category(
        "פנאי", EXPENSE, CASH_FLOW,
        ("חוגים", "יציאות וטיולים", "תחביבים", "מתנות לאחרים"),
    ),
    Category("תרומות", EXPENSE, CASH_FLOW),
    Category("עמלות", EXPENSE, CASH_FLOW, ("עמלות בנק", "דמי כרטיס")),
    Category("הוצאה שוטפת אחרת", EXPENSE, CASH_FLOW, label="אחר"),
    Category("רכב", EXPENSE, NON_CASH_FLOW, ("תיקונים", "טסט", "אגרות")),
    Category("בית", EXPENSE, NON_CASH_FLOW, ("מוצרי חשמל", "ריהוט ועיצוב", "תיקונים")),
    Category("קורסים", EXPENSE, NON_CASH_FLOW),
    Category("חופשות", EXPENSE, NON_CASH_FLOW, ("טיסות", "לינה", "הוצאות בחופשה")),
    Category("הוצאה חד-פעמית אחרת", EXPENSE, NON_CASH_FLOW, label="אחר"),
)  # fmt: skip

# Money moving between the household's own accounts, including the monthly
# credit-card charge in the bank file. Never counted as income or expense.
INTERNAL_TRANSFER = "העברה פנימית"

CATEGORY_BY_NAME = {category.name: category for category in CATEGORIES}
CATEGORY_NAMES = (*CATEGORY_BY_NAME, INTERNAL_TRANSFER)

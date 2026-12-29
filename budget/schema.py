"""The columns and categories the whole project relies on.

This is the single source of truth. docs/data-contract.md explains it in
Hebrew, and tests/test_schema.py fails if the two stop matching.
"""

from dataclasses import dataclass

INCOME = "הכנסה"
EXPENSE = "הוצאה"

CASH_FLOW = "תזרימי"
NON_CASH_FLOW = "לא תזרימי"
KINDS = (CASH_FLOW, NON_CASH_FLOW)

PARTNER_A = "בן זוג א'"
PARTNER_B = "בן זוג ב'"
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

# Column name in the files -> Hebrew name.
TRANSACTION_COLUMNS = {
    "id": "מספר מזהה",
    "date": "תאריך",
    "description": "תיאור",
    "amount": "סכום",
    "source": "מקור",
    "category": "קטגוריה",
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
    label: str = ""  # shorter name for the screen, when it differs

    @property
    def display(self) -> str:
        return self.label or self.name


CATEGORIES = (
    Category("משכורת", INCOME, CASH_FLOW),
    Category("העברה מהעסק", INCOME, CASH_FLOW),
    Category("מענקים", INCOME, NON_CASH_FLOW),
    Category("מלגות", INCOME, NON_CASH_FLOW),
    Category("מתנות", INCOME, NON_CASH_FLOW),
    Category("הכנסה אחרת", INCOME, NON_CASH_FLOW, "אחר"),
    Category("דיור", EXPENSE, CASH_FLOW),
    Category("חשבונות", EXPENSE, CASH_FLOW),
    Category("סופר", EXPENSE, CASH_FLOW),
    Category("מסעדות", EXPENSE, CASH_FLOW),
    Category("דלק ותחבורה", EXPENSE, CASH_FLOW),
    Category("ביטוחים ובריאות", EXPENSE, CASH_FLOW),
    Category("לימודים", EXPENSE, CASH_FLOW),
    Category("תקשורת ומנויים", EXPENSE, CASH_FLOW),
    Category("ביגוד וטיפוח", EXPENSE, CASH_FLOW),
    Category("פנאי ומתנות", EXPENSE, CASH_FLOW),
    Category("עמלות", EXPENSE, CASH_FLOW),
    Category("הוצאה תזרימית אחרת", EXPENSE, CASH_FLOW, "אחר"),
    Category("תיקון רכב", EXPENSE, NON_CASH_FLOW),
    Category("טסט ואגרות", EXPENSE, NON_CASH_FLOW),
    Category("מוצרי חשמל ובית", EXPENSE, NON_CASH_FLOW),
    Category("קורסים", EXPENSE, NON_CASH_FLOW),
    Category("חופשות", EXPENSE, NON_CASH_FLOW),
    Category("הוצאה לא תזרימית אחרת", EXPENSE, NON_CASH_FLOW, "אחר"),
)

# Money moving between the household's own accounts, including the monthly
# credit-card charge in the bank file. Never counted as income or expense.
INTERNAL_TRANSFER = "העברה פנימית"

CATEGORY_BY_NAME = {category.name: category for category in CATEGORIES}
CATEGORY_NAMES = (*CATEGORY_BY_NAME, INTERNAL_TRANSFER)

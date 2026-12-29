"""Made-up monthly totals, only so the screens can be designed and judged.

Delete this file once real totals are computed from the files in data/.
Until then, monthly_totals() is the one function to replace: the screens use
nothing else from here, apart from the sample item in the review list.
"""

import pandas as pd

from budget.schema import CATEGORY_BY_NAME, JOINT, PARTNER_A, PARTNER_B

YEAR = 2026

# (category, owner) -> twelve amounts in NIS, January to December.
_AMOUNTS = {
    ("משכורת", PARTNER_A): [11200] * 6 + [11600] * 6,
    ("העברה מהעסק", PARTNER_B): [7000, 6500, 8000, 7500, 7000, 8200, 7800, 5000, 7200, 6800, 8500, 9000],
    ("מענקים", PARTNER_A): [0, 0, 0, 2400, 0, 0, 0, 0, 0, 0, 0, 0],
    ("מלגות", PARTNER_B): [0, 0, 5000, 0, 0, 0, 0, 0, 0, 0, 5000, 0],
    ("מתנות", PARTNER_A): [0, 0, 0, 1000, 0, 0, 0, 0, 1500, 0, 0, 0],
    ("מתנות", PARTNER_B): [0, 0, 0, 1000, 0, 0, 0, 0, 1200, 0, 0, 600],
    ("דיור", JOINT): [5200] * 12,
    ("חשבונות", JOINT): [940, 980, 820, 690, 640, 780, 960, 1040, 860, 700, 720, 890],
    ("סופר", JOINT): [2650, 2480, 2890, 3240, 2560, 2610, 2700, 2380, 3350, 2720, 2590, 2740],
    ("מסעדות", JOINT): [720, 640, 810, 590, 880, 760, 940, 1120, 680, 790, 730, 860],
    ("דלק ותחבורה", JOINT): [980, 910, 1040, 1120, 960, 990, 1080, 1260, 1010, 970, 940, 1020],
    ("ביטוחים ובריאות", JOINT): [740, 740, 910, 740, 740, 820, 740, 740, 740, 960, 740, 740],
    ("לימודים", JOINT): [1100, 1100, 1100, 1100, 1100, 1100, 0, 0, 0, 1100, 1100, 1100],
    ("תקשורת ומנויים", JOINT): [330] * 12,
    ("ביגוד וטיפוח", JOINT): [420, 310, 680, 540, 390, 610, 480, 350, 820, 440, 760, 520],
    ("פנאי ומתנות", JOINT): [480, 390, 560, 620, 710, 640, 590, 830, 740, 450, 520, 680],
    ("עמלות", JOINT): [34] * 12,
    ("הוצאה תזרימית אחרת", JOINT): [120, 90, 150, 80, 210, 130, 90, 160, 110, 140, 100, 170],
    ("תיקון רכב", JOINT): [0, 1850, 0, 0, 0, 0, 1400, 0, 0, 0, 0, 0],
    ("טסט ואגרות", JOINT): [0, 0, 0, 0, 1650, 0, 0, 0, 0, 0, 0, 0],
    ("מוצרי חשמל ובית", JOINT): [0, 0, 3200, 0, 0, 0, 0, 0, 0, 0, 2900, 0],
    ("קורסים", JOINT): [0, 0, 0, 0, 0, 0, 0, 0, 0, 2400, 0, 0],
    ("חופשות", JOINT): [0, 0, 0, 0, 0, 0, 0, 9800, 0, 0, 0, 1900],
}

REVIEW_ITEM = "קנייה של ₪1,480 סווגה כביגוד וטיפוח. זו הוצאה לא תזרימית?"


def monthly_totals() -> pd.DataFrame:
    """One row per month, category, kind and owner, with a positive amount."""
    return pd.DataFrame(
        [
            {
                "year": YEAR,
                "month": month,
                "category": name,
                "direction": CATEGORY_BY_NAME[name].direction,
                "kind": CATEGORY_BY_NAME[name].kind,
                "owner": owner,
                "amount": float(amount),
            }
            for (name, owner), amounts in _AMOUNTS.items()
            for month, amount in enumerate(amounts, start=1)
            if amount
        ]
    )

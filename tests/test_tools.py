import csv
import json
from pathlib import Path

import pytest

from budget import figures
from budget.saved import commit, load_saved
from tools import TOOLS, load_data, run_tool, schemas

ROOT = Path(__file__).parents[1]
CLOTHES = {"date": "2026-07-21", "amount": 1480}
DOUBLE = {"action": "מחיקת חיוב כפול", "date": "2026-05-13", "amount": 463.7}

# Kind of case in the answer key -> what the tool calls it. The other kinds
# are cases where the tool must stay silent.
FOUND_AS = {
    "העברה לא ברורה": "ממתין לסיווג",
    "הוראה זדונית בתיאור": "ממתין לסיווג",
    "ממתין לסיווג": "ממתין לסיווג",
    "חיוב כפול": "חיוב כפול",
    "סכום חריג": "סכום חריג",
    "הוצאה גדולה חד-פעמית": "הוצאה גדולה חד-פעמית",
    "שכר דירה חסר": "תשלום חסר",
    "תלוש לא תואם לבנק": "מסמך לא תואם לבנק",
}


def test_exactly_four_tools_with_a_schema_that_matches_the_function():
    assert list(TOOLS) == ["list_transactions", "find_issues", "summarize", "save"]
    for schema in schemas():
        function = TOOLS[schema["function"]["name"]].function
        names = function.__code__.co_varnames[1 : function.__code__.co_argcount]
        assert list(schema["function"]["parameters"]["properties"]) == list(names)
    json.dumps(schemas())


def test_find_issues_finds_every_planted_case_and_nothing_else():
    with open(ROOT / "data" / "planted_cases.csv", encoding="utf-8-sig", newline="") as file:
        cases = [case for case in csv.DictReader(file) if case["type"] in FOUND_AS]
    expected = sorted((int(case["month"]), FOUND_AS[case["type"]]) for case in cases)
    found = run_tool("find_issues", {}).data["בעיות"]
    assert sorted((int(i["תאריך"][5:7]), i["בעיה"]) for i in found) == expected


def test_no_code_the_agent_uses_opens_the_answer_key():
    for folder in ("agent", "tools", "budget"):
        for file in (ROOT / folder).glob("*.py"):
            lines = file.read_text(encoding="utf-8").splitlines()
            assert not [line for line in lines if "planted_cases" in line and "Never reads" not in line]


@pytest.mark.parametrize("month", [*range(1, 13), None])
def test_the_summary_equals_the_screens(month):
    totals = load_data().totals
    summary = run_tool("summarize", {"month": month}).data
    label = "יתרה חודשית" if month else "יתרה שנתית"
    assert summary[label] == round(figures.left_for_savings(totals, 2026, month).total, 2)
    assert summary["סך הכנסות"] - summary["סך הוצאות"] == pytest.approx(summary[label], abs=0.02)


@pytest.mark.parametrize("month", [7, None])
def test_the_list_and_the_summary_agree_on_a_category(month):
    listed = run_tool("list_transactions", {"month": month, "category": "סופר", "limit": 1}).data
    summary = run_tool("summarize", {"month": month, "category": "סופר"}).data
    assert len(listed["תנועות"]) == 1 < listed["מספר תנועות"]
    assert listed["סך הוצאות"] == summary["סכום בתקופה"]


def test_the_largest_expense():
    asked = {"month": 8, "direction": "הוצאה", "kind": "חד-פעמי", "sort": "סכום", "limit": 1}
    assert run_tool("list_transactions", asked).data["תנועות"][0]["תיאור"] == "כרטיסי טיסה"


@pytest.mark.parametrize(
    "name, arguments, words",
    [
        ("list_transactions", {"category": "חתול"}, "אין קטגוריה"),
        ("list_transactions", {"category": "מסעדות"}, "אוכל בחוץ"),
        ("list_transactions", {"month": 13}, "בין 1 ל-12"),
        ("list_transactions", {"month": "יולי"}, "צריך מספר"),
        ("list_transactions", {"color": "red"}, "לא מכיר"),
        ("summarize", {"year": 2020}, "אין נתונים"),
        ("save", {}, "צריך לבחור פעולה"),
        ("save", {"action": "קביעת סוג"}, "צריך תאריך"),
        ("save", {"action": "קביעת סוג", "date": "2026-07-21", "amount": 5}, "לא נמצאה"),
        ("save", {"action": "קביעת קטגוריה", **CLOTHES, "category": "רכב"}, "פירוט של רכב"),
        ("save", {"action": "קביעת קטגוריה", **CLOTHES, "category": "משכורת"}, "הכנסות"),
        ("save", {"action": "מחיקת חיוב כפול", **CLOTHES}, "פעם אחת"),
        ("save", {"action": "סגירת חודש", "year": 2026, "month": 12}, "בלי קטגוריה: 6"),
        ("delete_all", {}, "אין כלי"),
    ],
)
def test_a_wrong_request_gets_a_clear_hebrew_reason(name, arguments, words):
    result = run_tool(name, arguments)
    assert words in result.data["שגיאה"]
    assert result.change is None


def test_the_save_tool_writes_nothing_until_approved(approved_file):
    before = run_tool("summarize", {"month": 5}).data["יתרה חודשית"]
    result = run_tool("save", DOUBLE)
    assert not approved_file.exists()
    assert run_tool("summarize", {"month": 5}).data["יתרה חודשית"] == before

    commit(result.change)
    after = run_tool("summarize", {"month": 5}).data["יתרה חודשית"]
    assert after == result.data["יתרה חודשית אחרי"] == pytest.approx(before + 463.7)
    assert run_tool("find_issues", {"month": 5}).data["מספר בעיות"] == 0


def test_changing_the_kind_moves_money_only_between_regular_and_one_off():
    before = run_tool("summarize", {"month": 7}).data
    commit(run_tool("save", {"action": "קביעת סוג", **CLOTHES, "kind": "חד-פעמי"}).change)
    after = run_tool("summarize", {"month": 7}).data
    assert after["יתרה חודשית"] == before["יתרה חודשית"]
    assert after["יתרה שוטפת"] == pytest.approx(before["יתרה שוטפת"] + 1480)


def test_every_issue_can_be_answered():
    """Classify or approve everything, and then nothing is left to ask."""
    for issue in run_tool("find_issues", {}).data["בעיות"]:
        place = {"date": issue["תאריך"], "amount": issue["סכום"], "description": issue["תיאור"]}
        if issue["בעיה"] == "ממתין לסיווג":
            assert "קטגוריה" in run_tool("save", {"action": "סימון כתקין", **place}).data["שגיאה"]
            place |= {"action": "קביעת קטגוריה", "category": "הוצאה שוטפת אחרת"}
        else:
            place["action"] = "סימון כתקין"
        commit(run_tool("save", place).change)
    assert run_tool("find_issues", {}).data["מספר בעיות"] == 0


def test_a_closed_month_opens_again_when_its_numbers_change():
    close = {"action": "סגירת חודש", "month": 7}
    commit(run_tool("save", close).change)
    assert run_tool("summarize", {"month": 7}).data["החודש נסגר"] == "כן"
    assert "כבר נסגר" in run_tool("save", close).data["שגיאה"]

    change = run_tool("save", {"action": "קביעת סוג", **CLOTHES, "kind": "חד-פעמי"})
    assert "יפתח" in change.data["הערה"]
    commit(change.change)
    assert load_saved().closed_months == ()


def test_the_supermarket_size_rule_wins_over_what_the_model_sent():
    row = {"action": "קביעת קטגוריה", "date": "2026-12-01", "amount": 129}
    result = run_tool("save", {**row, "category": "סופר", "subcategory": "קניות גדולות"})
    assert "השלמות" in result.data["אחרי"]


@pytest.mark.parametrize("sent", [{"subcategory": "ציוד לימודי"}, {"category": "ציוד לימודי"}])
def test_a_sub_category_alone_is_enough_when_only_one_category_has_it(sent):
    row = {"action": "קביעת קטגוריה", "date": "2026-12-01", "amount": 129}
    assert run_tool("save", row | sent).data["אחרי"].startswith("לימודים, ציוד לימודי")


def test_no_ids_in_anything_the_tools_return():
    data = load_data()
    ids = {*data.transactions["id"], *data.documents["id"]}
    calls = [
        ("list_transactions", {"month": 5, "limit": 50}),
        ("list_transactions", {"source": "מסמכים"}),
        ("find_issues", {}),
        ("summarize", {}),
        ("save", DOUBLE),
    ]
    for name, arguments in calls:
        result = run_tool(name, arguments, data)
        shown = json.dumps(result.data, ensure_ascii=False) + result.table.to_csv()
        assert not any(id_ in shown for id_ in ids)


def test_the_newest_come_first_and_the_answer_says_that_some_are_missing():
    data = run_tool("list_transactions", {"source": "ביט/פייבוקס", "limit": 5}).data
    dates = [row["תאריך"] for row in data["תנועות"]]
    assert dates == sorted(dates, reverse=True) and dates[0].startswith("2026-12")
    assert "5 האחרונות מתוך 48" in data["הערה"]
    assert data["תנועות בלי קטגוריה"] == 4


def test_the_parts_are_added_up_by_the_tool():
    for month in range(1, 13):
        parts = run_tool("list_transactions", {"month": month, "category": "סופר"}).data["סכום לפי פירוט"]
        whole = run_tool("summarize", {"month": month, "category": "סופר"}).data
        assert {name.split(", ")[1]: amount for name, amount in parts.items()} == whole["פירוט בתקופה"]
    # One part, or too many, is not worth listing.
    assert "סכום לפי פירוט" not in run_tool("list_transactions", {"subcategory": "חשמל"}).data
    assert "סכום לפי פירוט" not in run_tool("list_transactions", {}).data

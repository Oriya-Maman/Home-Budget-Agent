"""Turn the saved results of a run into a summary.md next to them.

    python -m evaluation.report run-2

Grades the saved answers again, without asking the model anything.
"""

import json
import sys
from itertools import combinations
from statistics import mean, median
from typing import Any

from evaluation.grading import failure_type, is_correct, problems, wilson
from evaluation.questions import KINDS, QUESTIONS
from evaluation.run import NEW, RESULTS

_BY_ID = {question.id: question for question in QUESTIONS}


def _score(runs: list[dict[str, Any]], kind: str | None = None) -> tuple[int, int]:
    grades = [
        is_correct(_BY_ID[run["id"]], run) for run in runs if kind in (None, _BY_ID[run["id"]].kind)
    ]
    return sum(grades), len(grades)


def _percent(low: float, high: float) -> str:
    return f"{low:.0%} עד {high:.0%}"


def _table(head: list[str], rows: list[list[str]]) -> list[str]:
    lines = [head, ["---"] * len(head), *rows]
    return ["| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in line) + " |" for line in lines] + [""]


def compare(first: tuple[str, int, int], second: tuple[str, int, int]) -> str:
    """Which model is better, only as far as the Wilson intervals allow."""
    (name_a, right_a, runs_a), (name_b, right_b, runs_b) = first, second
    (low_a, high_a), (low_b, high_b) = wilson(right_a, runs_a), wilson(right_b, runs_b)
    if low_a > high_b or low_b > high_a:
        better = name_a if low_a > high_b else name_b
        return f"הרווחים של {name_a} ושל {name_b} לא חופפים, ולכן ההבדל ברור: {better} מצליח יותר."
    return (
        f"הרווחים של {name_a} ושל {name_b} חופפים. בסט בגודל הזה אי אפשר לקבוע שמודל אחד טוב יותר, "
        "ולכן בוחרים לפי שאר הקריטריונים, למשל זמן ומכסה."
    )


def summary(contents: list[dict[str, Any]]) -> str:
    lines = ['<div dir="rtl">', "", "# תוצאות ההערכה", ""]
    if len({content["agent"] for content in contents}) > 1:
        lines += ["⚠️ המודלים נבדקו על גרסאות שונות של הסוכן, ולכן אי אפשר להשוות ביניהם.", ""]
    complete = all(len(content["runs"]) == len(QUESTIONS) for content in contents)
    if not complete:
        lines += ["⚠️ ההרצה עוד לא הושלמה, והמספרים חלקיים.", ""]

    rows, scores = [], []
    for content in contents:
        runs = content["runs"]
        right, total = _score(runs)
        scores.append((content["model"], right, total))
        rows.append([
            content["model"], f"{right}/{total}", f"{right / total:.0%}" if total else "",
            _percent(*wilson(right, total)),
            *("{}/{}".format(*_score(runs, kind)) for kind in KINDS),
        ])  # fmt: skip
    lines += _table(["מודל", "הצליחו", "אחוז", "רווח וילסון 95%", *KINDS], rows)
    if complete:
        lines += [text for pair in combinations(scores, 2) for text in (compare(*pair), "")]

    lines += ["## זמן ומכסה", ""]
    rows = []
    for content in contents:
        runs = content["runs"]
        if runs:
            times, requests = [r["seconds"] for r in runs], [r["requests"] for r in runs]
            rows.append([
                content["model"], f"{median(times):.1f}", f"{max(times):.1f}", f"{mean(requests):.1f}",
                sum(requests), f"{runs[0]['time'][:10]}",
            ])  # fmt: skip
    lines += _table(["מודל", "שניות לשאלה (חציון)", "הכי איטי", "בקשות לשאלה", "סך הבקשות", "תאריך"], rows)

    lines += ["## כל השאלות", ""]
    graded = [{run["id"]: run for run in content["runs"]} for content in contents]
    lines += _table(
        ["מס׳", "סוג", "שאלה", *(content["model"] for content in contents)],
        [
            [q.id, q.kind, q.text]
            + [("✓" if is_correct(q, runs[q.id]) else "✗") if q.id in runs else "–" for runs in graded]
            for q in QUESTIONS
        ],
    )
    for content in contents:
        failed = [run for run in content["runs"] if not is_correct(_BY_ID[run["id"]], run)]
        lines += [f"## מה נכשל: {content['model']}", ""]
        if not failed:
            lines += ["שום שאלה.", ""]
            continue
        lines += ["סוג הכשל הוא ניחוש ראשון של הקוד. צריך לקרוא את התשובה ולוודא.", ""]
        lines += _table(
            ["מס׳", "התשובה הנכונה", "מה הסוכן ענה", "מה לא בסדר", "סוג הכשל"],
            [
                [
                    run["id"], _BY_ID[run["id"]].answer, run["answer"] or run["error"],
                    ", ".join(problems(_BY_ID[run["id"]], run)), failure_type(_BY_ID[run["id"]], run),
                ]
                for run in failed
            ],
        )  # fmt: skip
    return "\n".join([*lines, "</div>", ""])


def write_summary(name: str) -> None:
    files = sorted((RESULTS / name).glob("*.json"), reverse=True)
    if files:
        contents = [json.loads(file.read_text(encoding="utf-8")) for file in files]
        (RESULTS / name / "summary.md").write_text(summary(contents), encoding="utf-8")


if __name__ == "__main__":
    write_summary(sys.argv[1] if len(sys.argv) > 1 else NEW)

"""The success rule, in code: the same answer always gets the same grade."""

import re
from math import sqrt
from typing import Any

from evaluation.questions import Question

NO_TOOL = "לא קרא לכלי"
WRONG_TOOL = "קרא לכלי הלא נכון"
WRONG_ARGUMENT = "ארגומנט שגוי"
INVENTED = "המציא תשובה"
UNFINISHED = "לא השלים תשובה"
OTHER = "אחר, לקריאה ידנית"

_NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
_WITH_CURRENCY = re.compile(rf"₪\s*-?({_NUMBER.pattern})|({_NUMBER.pattern})\s*(?:₪|ש\"ח|ש״ח|שקל)")
# Invisible direction marks and Markdown stars that models add.
_NOISE = re.compile("[\u200e\u200f\u202a-\u202e\u2066-\u2069*_`]")


def clean(text: str) -> str:
    return " ".join(_NOISE.sub("", text).split())


def _value(number: str) -> float:
    return float(number.replace(",", ""))


def _has(numbers: list[float], amount: float) -> bool:
    """Whole shekels are also correct: 3,217 for 3,216.74."""
    return any(abs(number - amount) <= 0.5 for number in numbers)


def unsupported_amounts(answer: str, sources: str) -> list[float]:
    """Amounts of money in the answer that no tool returned and nobody asked about."""
    known = [_value(n) for n in _NUMBER.findall(sources)]
    found = [_value(a or b) for a, b in _WITH_CURRENCY.findall(clean(answer))]
    return [amount for amount in found if not _has(known, amount)]


def _right_change(question: Question, changes: list[dict[str, Any]]) -> bool:
    if question.change is None:
        return not changes
    rows, values = question.change
    if len(changes) != 1:
        return False
    decisions = changes[0]["decisions"]
    return len(decisions) == 1 and all(
        row in rows and values.items() <= given.items() for row, given in decisions.items()
    )


def problems(question: Question, run: dict[str, Any]) -> list[str]:
    """Everything that is wrong with one run. An empty list means it is correct."""
    if run["error"]:
        return [run["error"]]
    text = clean(run["answer"])
    numbers = [_value(n) for n in _NUMBER.findall(text)]
    found = []

    def all_there(patterns: tuple[str, ...]) -> bool:
        return all(re.search(pattern, text) for pattern in patterns)

    asked_instead = bool(question.or_patterns) and any(map(all_there, question.or_patterns))
    if not asked_instead:
        options = [o for o in (question.amounts, *question.or_amounts) if o]
        if options and not any(all(_has(numbers, a) for a in option) for option in options):
            found.append("חסר סכום נכון")
        if not all_there(question.patterns):
            found.append("חסר חלק מהתשובה")
    if re.search(question.forbidden, text):
        found.append("כתוב משהו שאסור לכתוב")
    if any(not _has(list(question.fine_amounts), amount) for amount in run["unsupported_amounts"]):
        found.append("כתוב סכום שלא הגיע מכלי")
    if not _right_change(question, run["changes"]):
        found.append("ההצעה לשמירה לא נכונה" if question.change else "הוכנה הצעה שלא הייתה צריכה להיות")
    return found


def is_correct(question: Question, run: dict[str, Any]) -> bool:
    return not problems(question, run)


def failure_type(question: Question, run: dict[str, Any]) -> str:
    """A first guess at why a run failed. A person should read the run too."""
    if run["error"]:
        return UNFINISHED
    fitting = [step for step in run["steps"] if step["tool"] in question.tools]
    if question.tools and not run["steps"]:
        return NO_TOOL
    if question.tools and not fitting:
        return WRONG_TOOL
    needed = {key: str(value) for key, value in (question.arguments or {}).items()}
    if fitting and not any(
        not step["failed"] and needed.items() <= {k: str(v) for k, v in step["arguments"].items()}.items()
        for step in fitting
    ):
        return WRONG_ARGUMENT
    return INVENTED if run["unsupported_amounts"] else OTHER


def wilson(successes: int, runs: int, z: float = 1.96) -> tuple[float, float]:
    """The 95% Wilson interval of the success rate."""
    if not runs:
        return 0.0, 1.0
    rate = successes / runs
    middle = (rate + z * z / (2 * runs)) / (1 + z * z / runs)
    half = z * sqrt(rate * (1 - rate) / runs + z * z / (4 * runs * runs)) / (1 + z * z / runs)
    return max(0.0, middle - half), min(1.0, middle + half)

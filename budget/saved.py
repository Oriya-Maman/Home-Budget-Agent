"""What the user approved, kept in one file so it is still there next time.

commit() is the only function in the project that writes. Only a click on
"אשר" may call it. The files in data/ never change.
"""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock

from budget.review import Decisions

FILE = Path(__file__).parents[1] / "saved" / "approved.json"
_lock = Lock()


class SaveError(Exception):
    """Saving failed. The message is in Hebrew, for the user."""


@dataclass(frozen=True)
class Saved:
    decisions: Decisions = field(default_factory=dict)
    dismissed: tuple[str, ...] = ()  # keys of issues the user said are fine
    closed_months: tuple[str, ...] = ()  # "2026-11"


@dataclass(frozen=True)
class Change:
    """One thing to save."""

    decisions: Decisions = field(default_factory=dict)
    dismissed: str = ""
    closes: str = ""
    reopens: str = ""  # a closed month whose numbers change is open again


def month_key(year: int, month: int) -> str:
    return f"{year}-{month:02}"


def load_saved() -> Saved:
    if not FILE.exists():
        return Saved()
    content = json.loads(FILE.read_text(encoding="utf-8"))
    return Saved(
        decisions=content["decisions"],
        dismissed=tuple(content["dismissed"]),
        closed_months=tuple(content["closed_months"]),
    )


def commit(change: Change) -> None:
    """Write an approved change to the file."""
    with _lock:
        try:
            saved = load_saved()
            closed = {*saved.closed_months, change.closes} - {change.reopens, ""}
            content = {
                "decisions": saved.decisions | change.decisions,
                "dismissed": sorted({*saved.dismissed, change.dismissed} - {""}),
                "closed_months": sorted(closed),
            }
            FILE.parent.mkdir(exist_ok=True)
            # Written aside and then swapped, so a crash cannot leave half a file.
            draft = FILE.with_suffix(".tmp")
            draft.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(draft, FILE)
        except (OSError, ValueError, KeyError) as error:
            raise SaveError("השמירה לא הצליחה. נסי שוב בעוד רגע.") from error

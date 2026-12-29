"""The connection point between the side panel and the agent.

The panel only calls ask(). Whoever builds the agent replaces the body of
ask() and keeps its signature and return type.
"""

from dataclasses import dataclass, field
from typing import Any

import pandas as pd


class AgentError(Exception):
    """A failure the user should read about. The message is shown as is, so
    write it in simple Hebrew (for example, when the provider returns 429)."""


@dataclass(frozen=True)
class Step:
    tool: str
    arguments: dict[str, Any]
    result: Any


@dataclass(frozen=True)
class AgentReply:
    text: str
    steps: list[Step] = field(default_factory=list)
    table: pd.DataFrame | None = None


def ask(question: str, history: list[dict[str, str]], model: str | None) -> AgentReply:
    """Answer one question.

    history holds the earlier messages of this conversation, oldest first, as
    {"role": "user" | "assistant", "text": ...}.
    """
    raise AgentError("הסוכן עוד לא מחובר. הוא יתווסף בשלב הבא של הפרויקט.")

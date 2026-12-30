"""The agent: the model picks a tool, reads the result, and goes on from there.

The panel only calls ask(). The model never saves: a change comes back in
AgentReply.proposals, and only the "אשר" button commits it.
"""

import json
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any

import openai
import pandas as pd

from agent.prompt import instructions
from budget.config import load_model_settings
from budget.saved import Change
from tools import TOOLS, BudgetData, ToolResult, load_data, run_tool, schemas

# One question normally takes 2 or 3 requests. This stops a model that loops.
MOST_REQUESTS = 6
# Earlier messages sent again with each question. More of them use up the quota.
MOST_HISTORY = 10
# Free models are sometimes very slow. After this long the user gets a clear
# message instead of waiting, for one request and for the whole question.
REQUEST_SECONDS = 30
QUESTION_SECONDS = 60
# How long to wait before the one retry when the model is overloaded.
RETRY_AFTER_SECONDS = 1.5

_log = logging.getLogger(__name__)


class AgentError(Exception):
    """A failure the user should read about. The message is shown as is, so
    write it in simple Hebrew (for example, when the provider returns 429)."""


@dataclass(frozen=True)
class Step:
    tool: str
    arguments: dict[str, Any]
    result: Any


@dataclass(frozen=True)
class Proposal:
    """A change that waits for a click on "אשר"."""

    text: str
    change: Change


@dataclass(frozen=True)
class AgentReply:
    text: str
    steps: list[Step] = field(default_factory=list)
    table: pd.DataFrame | None = None
    proposals: list[Proposal] = field(default_factory=list)
    requests: int = 0  # how many times the model was called, for the quota


# The model says it did something that only the save tool can prepare.
_CLAIMS_CHANGE = re.compile("הכנתי|הוכנה|הוכנו|שמרתי|מחקתי|סיווגתי|סגרתי|עדכנתי|שיניתי")
_NO_PROPOSAL = (
    "בדיקה אוטומטית: כתבת שהכנת שינוי, אבל לא הופעל הכלי save או שהוא החזיר שגיאה, ולכן אין הצעה. "
    "להפעיל עכשיו את save. אם חסר פרט, לשאול עליו, ולא לכתוב שהוכנה הצעה."
)
_NOT_PREPARED = (
    "לא הצלחתי להכין את ההצעה, ולכן שום דבר לא השתנה. "
    "אפשר לנסות שוב ולכתוב את התיאור, התאריך והסכום של התנועה."
)

_TOO_SLOW = "המודל איטי עכשיו ולא ענה בזמן. כדאי לבחור מודל אחר בהגדרות ולשאול שוב."


def _explain(error: openai.APIError) -> str:
    """What to tell the user. The details go to the log, not to the screen."""
    if isinstance(error, openai.RateLimitError):
        return "הגענו למגבלת השאלות של המודל החינמי. אפשר לנסות שוב בעוד דקה, או לבחור מודל אחר בהגדרות."
    # Gemini answers 400, not 401, when the key is wrong.
    if isinstance(error, (openai.AuthenticationError, openai.PermissionDeniedError)) or (
        "api key" in str(error.body).lower()
    ):
        return "המפתח של המודל לא התקבל. צריך לבדוק אותו בהגדרות של האתר (Secrets)."
    if isinstance(error, openai.NotFoundError):
        return "המודל הזה לא זמין. אפשר לבחור מודל אחר בהגדרות."
    if isinstance(error, openai.APITimeoutError):
        return _TOO_SLOW
    if isinstance(error, openai.APIConnectionError):
        return "אין תשובה מהמודל. אפשר לנסות שוב בעוד רגע."
    if isinstance(error, openai.InternalServerError):
        return "המודל עמוס עכשיו. אפשר לנסות שוב בעוד רגע, או לבחור מודל אחר בהגדרות."
    return "המודל לא הצליח לענות. אפשר לנסות שוב, או לבחור מודל אחר בהגדרות."


def _call_model(client: openai.OpenAI, deadline: float, **request: Any) -> Any:
    """One request, and one more try if the model is overloaded and time is left."""
    for last_try in (False, True):
        left = deadline - time.monotonic()
        if left <= 0:
            raise AgentError(_TOO_SLOW)
        try:
            return client.chat.completions.create(timeout=min(left, REQUEST_SECONDS), **request)
        except openai.APIError as error:
            _log.warning("The model request failed: %s %s", error, error.body)
            if last_try or not isinstance(error, openai.InternalServerError):
                raise AgentError(_explain(error)) from error
            time.sleep(RETRY_AFTER_SECONDS)


def _use_tool(name: str, raw_arguments: str, data: BudgetData) -> tuple[dict[str, Any], ToolResult]:
    try:
        arguments = json.loads(raw_arguments or "{}")
    except json.JSONDecodeError:
        arguments = None
    if not isinstance(arguments, dict):
        return {}, ToolResult({"שגיאה": "הבקשה לא הגיעה בצורה תקינה. צריך לשלוח אותה שוב"})
    # Some models send null for everything they did not choose.
    arguments = {key: value for key, value in arguments.items() if value is not None}
    try:
        return arguments, run_tool(name, arguments, data)
    except Exception:  # a bug in a tool must not end the conversation
        _log.exception("The tool %s failed", name)
        return arguments, ToolResult({"שגיאה": "הכלי נכשל. אפשר לנסות בקשה אחרת"})


def ask(question: str, history: list[dict[str, str]], model: str | None) -> AgentReply:
    """Answer one question.

    history holds the earlier messages of this conversation, oldest first, as
    {"role": "user" | "assistant", "text": ...}.
    """
    settings = load_model_settings()
    if not (settings.base_url and settings.api_key and model):
        raise AgentError("הסוכן עוד לא מחובר למודל. צריך להגדיר מפתח, כתובת ושם של מודל.")

    data = load_data()
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": instructions(data)},
        *({"role": m["role"], "content": m["text"]} for m in history[-MOST_HISTORY:]),
        {"role": "user", "content": question},
    ]
    steps: list[Step] = []
    proposals: list[Proposal] = []
    table = None
    reminded = False

    # The library's own retries can wait up to two minutes, so they are off.
    client = openai.OpenAI(
        base_url=settings.base_url, api_key=settings.api_key, max_retries=0
    )
    deadline = time.monotonic() + QUESTION_SECONDS
    for request in range(1, MOST_REQUESTS + 1):
        response = _call_model(
            client, deadline, model=model, messages=messages, tools=schemas()
        )
        if not response.choices:
            raise AgentError("המודל החזיר תשובה ריקה. אפשר לנסות שוב.")
        message = response.choices[0].message

        if not message.tool_calls:
            text = (message.content or "").strip()
            if not text:
                raise AgentError("המודל החזיר תשובה ריקה. אפשר לנסות שוב.")
            if _CLAIMS_CHANGE.search(text) and not proposals:
                # Without a proposal there is no "אשר" button, so the claim is false.
                if reminded or request == MOST_REQUESTS:
                    return AgentReply(_NOT_PREPARED, steps, None, [], request)
                reminded = True
                messages.append(message.model_dump(exclude_none=True))
                messages.append({"role": "user", "content": _NO_PROPOSAL})
                continue
            # Next to a proposal, the search that led to it is only noise.
            return AgentReply(text, steps, None if proposals else table, proposals, request)

        # Sent back whole: Gemini rejects its own tool calls without the
        # signature it attached to them.
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            name = call.function.name
            arguments, result = _use_tool(name, call.function.arguments, data)
            steps.append(Step(TOOLS[name].label if name in TOOLS else name, arguments, result.data))
            if result.change:
                proposals.append(Proposal(result.data["הצעה"], result.change))
            elif result.table is not None:
                table = result.table
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result.data, ensure_ascii=False),
                }
            )
    raise AgentError("השאלה הזו הייתה ארוכה מדי בשבילי. אפשר לחלק אותה לשתי שאלות קצרות.")

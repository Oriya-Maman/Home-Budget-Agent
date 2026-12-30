"""Ask every question on every model and keep the results.

    python -m evaluation.run            # continues where it stopped
    python -m evaluation.run --fresh    # starts again and deletes the results in its folder

The results go to evaluation/results/new/, or to another folder with --name.
To keep a finished run, rename its folder.

The models and the key come from the environment, like in the app. Every
question is a new conversation on the original data: approved changes are
ignored, and nothing is ever saved to saved/.
"""

import argparse
import hashlib
import json
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import openai

from agent import runner
from agent.prompt import instructions
from budget import saved
from budget.config import load_model_settings
from evaluation.grading import is_correct, unsupported_amounts
from evaluation.questions import QUESTIONS, Question
from tools import TOOLS, load_data, schemas

RESULTS = Path(__file__).parent / "results"
# Free models allow about 15 requests a minute. This stays below it.
REQUESTS_PER_MINUTE = 10
TRIES = 3
NEW = "new"  # the folder of a run that is not finished or not kept yet
WAIT_SECONDS = 65  # after a rate limit or an overloaded model

_NAMES = {tool.label: name for name, tool in TOOLS.items()}


class ServiceProblem(Exception):
    """The provider did not answer. It says nothing about the agent, so the
    question is not graded and is asked again later."""


class SettingsProblem(Exception):
    """A wrong key or model name. Trying again will not help."""


def fingerprint() -> str:
    """Changes when the instructions, tools or questions change, so that only
    runs of the same agent are compared."""
    content = [instructions(load_data()), schemas(), [(q.id, q.text) for q in QUESTIONS]]
    return hashlib.sha256(json.dumps(content, ensure_ascii=False).encode()).hexdigest()[:12]


def _is_service_problem(error: runner.AgentError) -> bool:
    cause = error.__cause__
    if isinstance(cause, (openai.AuthenticationError, openai.PermissionDeniedError, openai.NotFoundError)) or (
        isinstance(cause, openai.APIError) and "api key" in str(cause.body).lower()
    ):
        raise SettingsProblem(str(error)) from error
    return str(error) == runner._TOO_SLOW or (
        isinstance(cause, openai.APIError) and not isinstance(cause, openai.BadRequestError)
    )


def ask_once(question: Question, model: str) -> dict[str, Any]:
    """One run: from the question to the final answer, in a new conversation."""
    requests = 0
    call_model = runner._call_model

    def counted(*args: Any, **kwargs: Any) -> Any:
        nonlocal requests
        requests += 1
        return call_model(*args, **kwargs)

    runner._call_model = counted
    started = time.perf_counter()
    reply, problem = runner.AgentReply(""), ""
    try:
        reply = runner.ask(question.text, [], model)
    except runner.AgentError as error:
        if _is_service_problem(error):
            raise ServiceProblem(str(error)) from error
        problem = str(error)
    finally:
        runner._call_model = call_model
    seconds = time.perf_counter() - started
    sources = question.text + json.dumps([s.result for s in reply.steps], ensure_ascii=False)
    return {
        "id": question.id,
        "question": question.text,
        "answer": reply.text,
        "error": problem,
        "steps": [
            {
                "tool": _NAMES.get(step.tool, step.tool),
                "arguments": step.arguments,
                "failed": "שגיאה" in step.result,
            }
            for step in reply.steps
        ],
        "proposals": [proposal.text for proposal in reply.proposals],
        "changes": [
            {"decisions": p.change.decisions, "closes": p.change.closes, "dismissed": p.change.dismissed}
            for p in reply.proposals
        ],
        "unsupported_amounts": unsupported_amounts(reply.text, sources),
        "seconds": round(seconds, 2),
        "requests": requests,
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def results_file(model: str, name: str) -> Path:
    return RESULTS / name / f"{model.replace('/', '--')}.json"


def _load(model: str, name: str, version: str, fresh: bool) -> dict[str, Any]:
    file = results_file(model, name)
    if fresh or not file.exists():
        return {"model": model, "agent": version, "runs": []}
    content = json.loads(file.read_text(encoding="utf-8"))
    if content["agent"] != version:
        raise SettingsProblem("הסוכן או השאלות השתנו מאז ההרצה הקודמת. צריך להתחיל מחדש עם --fresh")
    return content


def _store(content: dict[str, Any], name: str) -> None:
    content["runs"].sort(key=lambda run: run["id"])
    file = results_file(content["model"], name)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(
        json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8"
    )


def run_all(models: tuple[str, ...], fresh: bool = False, name: str = NEW) -> bool:
    """Ask what is still missing. True when every model answered everything."""
    # A path with no file: the runs always start from the original data.
    original, saved.FILE = saved.FILE, Path(tempfile.mkdtemp()) / "approved.json"
    try:
        version = fingerprint()
        results = {model: _load(model, name, version, fresh) for model in models}
        if fresh:
            for content in results.values():
                _store(content, name)
        ready = dict.fromkeys(models, 0.0)
        stopped: set[str] = set()
        for question in QUESTIONS:
            for model in models:  # in turns, so each one rests while the other works
                done = {run["id"] for run in results[model]["runs"]}
                if question.id in done or model in stopped:
                    continue
                for attempt in range(1, TRIES + 1):
                    time.sleep(max(0.0, ready[model] - time.monotonic()))
                    started = time.monotonic()
                    try:
                        run = ask_once(question, model)
                    except ServiceProblem as problem:
                        print(f"   {model}: {problem}", flush=True)
                        if attempt == TRIES:
                            stopped.add(model)
                            print(f"   {model}: עוצרים כאן. אפשר להריץ שוב מאוחר יותר, וזה ימשיך מאותה שאלה.", flush=True)
                        ready[model] = time.monotonic() + WAIT_SECONDS
                        continue
                    ready[model] = started + run["requests"] * 60 / REQUESTS_PER_MINUTE
                    results[model]["runs"].append(run)
                    _store(results[model], name)
                    mark = "✓" if is_correct(question, run) else "✗"
                    print(f"{mark} שאלה {question.id} מתוך {len(QUESTIONS)} · {model} · {run['seconds']} שניות", flush=True)
                    break
        return all(len(content["runs"]) == len(QUESTIONS) for content in results.values())
    finally:
        saved.FILE = original


def main() -> None:
    parser = argparse.ArgumentParser(description="הרצת שאלות הבדיקה")
    parser.add_argument("--fresh", action="store_true", help="למחוק תוצאות קודמות ולהתחיל מחדש")
    parser.add_argument("--name", default=NEW, help="שם התיקייה לתוצאות")
    options = parser.parse_args()
    settings = load_model_settings()
    if not (settings.base_url and settings.api_key and settings.models):
        raise SystemExit("חסרים כתובת, מפתח או שמות מודלים. ההסבר ב-evaluation/README.md")
    try:
        complete = run_all(settings.models, options.fresh, options.name)
    except SettingsProblem as problem:
        raise SystemExit(str(problem)) from None
    from evaluation.report import write_summary

    write_summary(options.name)
    print("\nסיימנו. הסיכום מוכן." if complete else "\nחלק מהשאלות עוד לא נשאלו. להריץ שוב מאוחר יותר.")


if __name__ == "__main__":
    main()

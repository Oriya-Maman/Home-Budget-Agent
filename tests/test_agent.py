"""The agent against a small fake provider on this computer, so no key is needed."""

import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread

import pytest
from streamlit.testing.v1 import AppTest

from agent import runner
from agent.runner import AgentError, ask
from tools import run_tool

APP = str(Path(__file__).parents[1] / "app.py")
DOUBLE = {"action": "מחיקת חיוב כפול", "date": "2026-05-13", "amount": 463.7}


def says(text):
    return 200, {"role": "assistant", "content": text}


def calls(*wanted):
    """The model asks for tools. Like Gemini, it signs the first call."""
    tool_calls = [
        {"id": f"call-{i}", "type": "function", "function": {"name": name, "arguments": arguments}}
        for i, (name, arguments) in enumerate(wanted)
    ]
    tool_calls[0]["extra_content"] = {"google": {"thought_signature": "signed"}}
    return 200, {"role": "assistant", "content": None, "tool_calls": tool_calls}


@pytest.fixture
def provider(monkeypatch):
    """Answers with provider.answers in order, and keeps what it was sent."""

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            server.received.append(json.loads(body))
            time.sleep(server.delay)
            answers = server.answers
            status, message = answers.pop(0) if len(answers) > 1 else answers[0]
            content = message if status != 200 else {
                "id": "1", "object": "chat.completion", "created": 1, "model": "fake",
                "choices": [{"index": 0, "finish_reason": "stop", "message": message}],
            }  # fmt: skip
            reply = json.dumps(content).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(reply)))
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.received, server.answers, server.delay = [], [], 0
    Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    monkeypatch.setenv("LLM_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
    monkeypatch.setenv("LLM_API_KEY", "not-a-real-key")
    monkeypatch.setenv("LLM_MODELS", "model-a,model-b")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setattr(runner, "RETRY_AFTER_SECONDS", 0)
    yield server
    server.shutdown()
    server.server_close()


def test_the_model_gets_the_tool_result_and_its_own_signature(provider):
    provider.answers = [
        calls(("list_transactions", '{"month": 7, "category": "סופר", "text": null}'), ("find_issues", "{}")),
        says("ביולי: ₪2,725.40"),
    ]
    reply = ask("כמה על סופר ביולי?", [{"role": "user", "text": "היי"}], "model-a")
    assert (reply.text, reply.requests) == ("ביולי: ₪2,725.40", 2)
    assert [step.tool for step in reply.steps] == ["הצגת תנועות", "איתור בעיות"]
    assert reply.steps[0].result["סך הוצאות"] == 2725.4

    first, second = provider.received
    assert first["model"] == "model-a" and len(first["tools"]) == 4
    assert [m["role"] for m in first["messages"]] == ["system", "user", "user"]
    assert [m["role"] for m in second["messages"][3:]] == ["assistant", "tool", "tool"]
    signed = second["messages"][3]["tool_calls"][0]
    assert signed["extra_content"]["google"]["thought_signature"] == "signed"
    assert "2725.4" in second["messages"][4]["content"]


def test_a_bad_tool_request_goes_back_to_the_model(provider):
    provider.answers = [calls(("summarize", "{oops")), calls(("fly", "{}")), says("לא הצלחתי")]
    reply = ask("?", [], "model-a")
    assert all("שגיאה" in step.result for step in reply.steps)
    assert len(reply.steps) == 2


def test_a_model_that_never_stops_is_stopped(provider):
    provider.answers = [calls(("find_issues", "{}"))]
    with pytest.raises(AgentError, match="שתי שאלות"):
        ask("?", [], "model-a")
    assert len(provider.received) == runner.MOST_REQUESTS


@pytest.mark.parametrize(
    "status, words",
    [(429, "מגבלת"), (401, "המפתח"), (404, "לא זמין"), (503, "עמוס"), (400, "לא הצליח")],
)
def test_provider_failures_are_explained_in_hebrew(provider, status, words):
    provider.answers = [(status, {"error": {"message": "secret detail"}})]
    with pytest.raises(AgentError, match=words) as error:
        ask("?", [], "model-a")
    assert "secret detail" not in str(error.value)


def test_gemini_reports_a_wrong_key_as_400(provider):
    provider.answers = [(400, [{"error": {"message": "Please pass a valid API key"}}])]
    with pytest.raises(AgentError, match="המפתח"):
        ask("?", [], "model-a")


def test_an_overloaded_model_gets_one_more_try(provider):
    provider.answers = [(503, {"error": {"message": "overloaded"}}), says("שלום")]
    assert ask("?", [], "model-a").text == "שלום"
    assert len(provider.received) == 2


def test_the_quota_message_comes_at_once(provider):
    provider.answers = [(429, {"error": {"message": "quota"}})]
    with pytest.raises(AgentError):
        ask("?", [], "model-a")
    assert len(provider.received) == 1


@pytest.mark.parametrize("limit", ["REQUEST_SECONDS", "QUESTION_SECONDS"])
def test_a_slow_model_is_stopped_with_a_clear_message(provider, monkeypatch, limit):
    provider.answers = [calls(("find_issues", "{}"))]
    provider.delay = 0.3
    monkeypatch.setattr(runner, limit, 0.1 if limit == "REQUEST_SECONDS" else 0.7)
    started = time.monotonic()
    with pytest.raises(AgentError, match="איטי"):
        ask("?", [], "model-a")
    assert time.monotonic() - started < 2


def test_an_empty_answer_is_explained(provider):
    provider.answers = [says("")]
    with pytest.raises(AgentError, match="ריקה"):
        ask("?", [], "model-a")


def test_no_connection_is_explained(provider, monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:1/v1")
    with pytest.raises(AgentError, match="אין תשובה"):
        ask("?", [], "model-a")


@pytest.mark.parametrize("button, status", [("approve-1", "נשמר"), ("cancel-1", "לא נשמר")])
def test_in_the_app_only_the_button_saves(provider, approved_file, button, status):
    provider.answers = [calls(("save", json.dumps(DOUBLE))), says("הכנתי הצעה")]
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.chat_input[0].set_value("תמחקי את הכפול במאי").run()
    assert not app.exception
    assert not approved_file.exists()

    app.button(key=button).click().run()
    assert not app.exception
    assert app.session_state.chat[1]["answered"] == status
    assert approved_file.exists() == (button == "approve-1")
    assert not [b for b in app.button if b.key == button]


BOOKS = {"action": "קביעת קטגוריה", "date": "2026-12-01", "amount": 129,
         "category": "לימודים", "subcategory": "ציוד לימודי"}  # fmt: skip
SEARCH = calls(("list_transactions", '{"text": "חנות ספרים"}'))


def test_a_claim_without_a_proposal_is_sent_back_until_save_is_used(provider):
    """What happened on the site: a search, and then "I prepared" with no button."""
    provider.answers = [SEARCH, says("הכנתי הצעה"), calls(("save", json.dumps(BOOKS))), says("הכנתי הצעה")]
    reply = ask("תסווג את הקנייה בחנות ספרים כציוד לימודי", [], "model-a")
    assert [step.tool for step in reply.steps] == ["הצגת תנועות", "שמירה"]
    assert len(reply.proposals) == 1
    assert reply.table is None
    assert "save" in provider.received[2]["messages"][-1]["content"]


def test_a_claim_that_stays_false_is_never_shown(provider):
    provider.answers = [SEARCH, says("הכנתי הצעה")]
    reply = ask("תסווג", [], "model-a")
    assert "לא הצלחתי" in reply.text and not reply.proposals
    assert len(provider.received) == 3


def test_an_offer_is_not_a_claim(provider):
    provider.answers = [says("להכין הצעה למחיקת החיוב המיותר?")]
    assert ask("?", [], "model-a").requests == 1


def test_one_click_saves_every_change_in_the_answer(provider):
    other = {"action": "מחיקת חיוב כפול", "date": "2026-08-06", "amount": 150}
    provider.answers = [calls(("save", json.dumps(DOUBLE)), ("save", json.dumps(other))), says("הכנתי")]
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.chat_input[0].set_value("כן, את שניהם").run()
    app.button(key="approve-1").click().run()
    assert not app.exception
    assert run_tool("find_issues", {"type": "חיוב כפול"}).data["מספר בעיות"] == 0


@pytest.mark.parametrize("tool, arguments", [("summarize", '{"category": "סופר"}'), ("summarize", "{}"),
    ("find_issues", "{}"), ("list_transactions", '{"source": "מסמכים"}')])
def test_the_app_shows_every_kind_of_result(provider, tool, arguments):
    provider.answers = [calls((tool, arguments)), says("הנה")]
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.button(key="example-0").click().run()
    app.run()
    assert not app.exception
    assert app.session_state.chat[1]["reply"].text == "הנה"


def test_the_steps_are_shown_in_words(provider):
    provider.answers = [
        calls(("list_transactions", '{"text": "ספרים", "month": 12}')),
        calls(("save", json.dumps(BOOKS))),
        calls(("summarize", '{"month": 99}')),
        says("הכנתי הצעה"),
    ]
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.button(key="example-0").click().run()
    assert not app.exception and not app.json
    shown = next(e.proto.body for e in app.get("html") if "step-name" in e.proto.body)
    for words in ("1. הצגת תנועות", "מילה בתיאור: ספרים", "חודש: דצמבר", "2. שמירה", "3. סיכום", "שגיאה"):
        assert words in shown
    assert "{" not in shown and "None" not in shown


def test_the_chosen_model_is_used(provider):
    provider.answers = [says("שלום")]
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.selectbox(key="model").set_value("model-b").run()
    app.button(key="example-0").click().run()
    assert provider.received[0]["model"] == "model-b"

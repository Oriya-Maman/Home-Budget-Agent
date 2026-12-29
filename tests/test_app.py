from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from ui.agent_panel import EXAMPLES

APP = str(Path(__file__).parents[1] / "app.py")


@pytest.fixture
def app():
    return AppTest.from_file(APP, default_timeout=30).run()


@pytest.mark.parametrize("screen", ["dashboard", "expenses", "income"])
@pytest.mark.parametrize("month", [0, 8])
def test_every_screen_opens(app, screen, month):
    app.switch_page(f"screens/{screen}.py").run()
    app.selectbox(key="month").set_value(month).run()
    assert not app.exception


def test_example_question_gets_a_clear_reply_and_new_chat_clears_it(app):
    app.button(key="example-0").click().run()
    assert not app.exception
    assert app.session_state.chat[0]["text"] == EXAMPLES[0]
    assert "עוד לא מחובר" in app.session_state.chat[1]["text"]

    next(b for b in app.button if b.label == "שיחה חדשה").click().run()
    assert app.session_state.chat == []
    assert app.button(key="example-0")

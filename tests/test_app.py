from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from ui.agent_panel import EXAMPLES

APP = str(Path(__file__).parents[1] / "app.py")


@pytest.fixture
def app():
    return AppTest.from_file(APP, default_timeout=30).run()


@pytest.mark.parametrize("screen", ["dashboard", "expenses", "income"])
@pytest.mark.parametrize("view", ["חודש", "שנה"])
def test_every_screen_opens(app, screen, view):
    app.switch_page(f"screens/{screen}.py").run()
    app.selectbox(key="month").set_value((2026, 8)).run()
    app.segmented_control(key="view").set_value(view).run()
    assert not app.exception


def test_the_chosen_month_survives_the_yearly_view(app):
    app.selectbox(key="month").set_value((2026, 8)).run()
    app.segmented_control(key="view").set_value("שנה").run()
    app.segmented_control(key="view").set_value("חודש").run()
    assert app.selectbox(key="month").value == (2026, 8)


@pytest.mark.parametrize("view", ["חודש", "שנה"])
def test_every_details_button_opens(app, view):
    app.segmented_control(key="view").set_value(view).run()
    keys = [b.key for b in app.button if b.key and b.key.startswith("details-")]
    assert keys
    for key in keys:
        app.button(key=key).click().run()
        assert not app.exception
        assert app.session_state.breakdown


def test_approving_a_transaction_shortens_the_review_list(app):
    waiting = len(app.session_state.waiting)
    app.button(key="approve").click().run()
    assert not app.exception
    assert len(app.session_state.waiting) == waiting - 1
    # It is saved: whoever opens the app next sees it too.
    again = AppTest.from_file(APP, default_timeout=30).run()
    assert len(again.session_state.waiting) == waiting - 1


def test_no_transaction_id_on_the_screens(app):
    ids = set(app.session_state.transactions["id"])
    app.button(key="details-0-8").click().run()
    shown = " ".join(element.proto.body for element in app.get("html"))
    assert "סופר מרכזי" in shown
    assert not any(id_ in shown for id_ in ids)


def test_example_question_gets_a_clear_reply_and_new_chat_clears_it(app):
    app.button(key="example-0").click().run()
    assert not app.exception
    assert app.session_state.chat[0]["text"] == EXAMPLES[0]
    assert "עוד לא מחובר" in app.session_state.chat[1]["text"]

    app.button(key="new-chat").click().run()
    assert app.session_state.chat == []

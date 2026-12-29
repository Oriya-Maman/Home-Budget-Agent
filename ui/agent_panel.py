"""The collapsible side panel: review list, chat and model picker."""

import streamlit as st

from agent.runner import AgentError, AgentReply, ask
from budget.config import load_model_settings
from budget.preview import REVIEW_ITEM

EXAMPLES = (
    "כמה הוצאנו החודש על סופר?",
    "יש חיובים כפולים החודש?",
    "כמה כדאי להפריש בחודש להוצאות לא תזרימיות?",
)


def _new_chat() -> None:
    st.session_state.chat = []
    st.session_state.question = None


def _set_question(question: str) -> None:
    st.session_state.question = question


def _show_review_list() -> None:
    with st.container(border=True):
        st.html('<div class="panel-label">לבדיקה</div>')
        st.write(REVIEW_ITEM)
        approve, reject = st.columns(2)
        clicked = approve.button("אשר", type="primary", width="stretch")
        clicked = reject.button("לא", width="stretch") or clicked
        if clicked:
            st.toast("זו דוגמה בלבד. השמירה תתווסף בשלב הבא.")


def _show_message(message: dict) -> None:
    with st.chat_message(message["role"]):
        st.write(message["text"])
        reply: AgentReply | None = message.get("reply")
        if reply is None:
            return
        if reply.table is not None:
            st.dataframe(reply.table, hide_index=True)
        if reply.steps:
            with st.expander("הצעדים של הסוכן"):
                for step in reply.steps:
                    st.write(f"**{step.tool}**")
                    st.json({"קלט": step.arguments, "תוצאה": step.result})


def _answer(question: str, model: str | None) -> dict:
    history = [{"role": m["role"], "text": m["text"]} for m in st.session_state.chat]
    try:
        with st.spinner("הסוכן עובד..."):
            reply = ask(question, history, model)
    except AgentError as error:
        return {"role": "assistant", "text": str(error)}
    return {"role": "assistant", "text": reply.text, "reply": reply}


def show_agent_panel() -> None:
    st.session_state.setdefault("chat", [])
    models = load_model_settings().models

    with st.sidebar:
        title, new_chat = st.columns([1, 1], vertical_alignment="center")
        title.html('<div class="panel-title">הסוכן</div>')
        new_chat.button("שיחה חדשה", on_click=_new_chat, width="stretch")

        _show_review_list()

        messages = st.container()
        examples = st.empty()
        typed = st.chat_input("שאלה לסוכן")
        model = st.selectbox(
            "מודל", models, placeholder="עוד לא הוגדר מודל", disabled=not models
        )

        question = typed or st.session_state.pop("question", None)
        with messages:
            for message in st.session_state.chat:
                _show_message(message)
            if question:
                asked = {"role": "user", "text": question}
                _show_message(asked)
                answer = _answer(question, model)
                _show_message(answer)
                st.session_state.chat += [asked, answer]

        if not st.session_state.chat:
            with examples.container():
                st.html('<div class="panel-label">אפשר לשאול למשל</div>')
                for i, example in enumerate(EXAMPLES):
                    st.button(
                        example, key=f"example-{i}", width="stretch",
                        on_click=_set_question, args=(example,),
                    )  # fmt: skip

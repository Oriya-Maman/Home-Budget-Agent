"""The collapsible side panel: review list, chat and settings."""

from datetime import date
from html import escape

import pandas as pd
import streamlit as st

from agent.runner import AgentError, AgentReply, ask
from budget.config import load_model_settings
from budget.review import choose_category, choose_kind, suggest_category
from budget.saved import Change, SaveError, commit, month_key
from budget.schema import CATEGORIES, EXPENSE, INCOME
from ui.charts import year_bars
from ui.format import money
from ui.icons import icon

EXAMPLES = (
    "כמה הוצאנו על סופר?",
    "יש חיובים כפולים השנה?",
    "כמה להפריש כל חודש?",
)


def _new_chat() -> None:
    st.session_state.chat = []
    st.session_state.question = None


def _set_question(question: str) -> None:
    st.session_state.question = question


def _decide(row: pd.Series, decision: dict[str, str]) -> None:
    month = month_key(row["year"], row["month"])
    try:
        commit(Change(decisions={row["id"]: decision}, reopens=month))
        st.session_state.message = "נשמר"
    except SaveError as error:
        st.session_state.message = str(error)


def _approve_category(row: pd.Series, picker: str) -> None:
    _decide(row, choose_category(*st.session_state[picker]))


def _later(transaction_id: str) -> None:
    st.session_state.put_off.append(transaction_id)


def _next_to_review(waiting: pd.DataFrame) -> pd.Series:
    """The first one that was not put off, and after all were, from the start."""
    fresh = waiting[~waiting["id"].isin(st.session_state.put_off)]
    if fresh.empty:
        st.session_state.put_off = []
        fresh = waiting
    return fresh.iloc[0]


def _show_review(waiting: pd.DataFrame) -> None:
    if waiting.empty:
        return
    row = _next_to_review(waiting)
    with st.container(key="review"):
        st.html(
            f'<div class="soft">לבדיקה: {len(waiting)}</div>'
            f'<div class="review-item">{escape(row["description"])}<br>'
            f'{money(-row["amount"], exact=True)} · '
            f'<span class="num">{row["date"].day}.{row["date"].month}</span></div>'
        )
        if row["category"]:
            st.html('<div class="review-item">זו הוצאה חד-פעמית?</div>')
            answers = st.container(horizontal=True, key="answers")
            answers.button(
                "אשר", type="primary", width="stretch", key="approve",
                on_click=_decide, args=(row, choose_kind(one_off=True)),
            )  # fmt: skip
            answers.button(
                "לא", width="stretch", key="reject",
                on_click=_decide, args=(row, choose_kind(one_off=False)),
            )  # fmt: skip
            return
        options = [
            (category.name, part)
            for category in CATEGORIES
            if category.direction == EXPENSE
            for part in category.subcategories or ("",)
        ]
        hint = suggest_category(row["description"])
        picker = f"category-{row['id']}"
        chosen = st.selectbox(
            "קטגוריה", options, index=options.index(hint) if hint else None, key=picker,
            format_func=lambda pair: " · ".join(filter(None, pair)),
            placeholder="בחירת קטגוריה", label_visibility="collapsed",
        )  # fmt: skip
        answers = st.container(horizontal=True, key="answers")
        answers.button(
            "אשר", type="primary", width="stretch", key="approve", disabled=chosen is None,
            on_click=_approve_category, args=(row, picker),
        )  # fmt: skip
        answers.button(
            "אחר כך", width="stretch", key="later", on_click=_later, args=(row["id"],)
        )


def _approve(index: int) -> None:
    message = st.session_state.chat[index]
    try:
        for proposal in message["reply"].proposals:
            commit(proposal.change)
        message["answered"] = "נשמר"
    except SaveError as error:
        st.session_state.message = str(error)


def _cancel(index: int) -> None:
    st.session_state.chat[index]["answered"] = "לא נשמר"


def _show_proposals(message: dict, index: int) -> None:
    with st.container(key=f"proposal-{index}"):
        lines = "".join(f"<div>{escape(p.text)}</div>" for p in message["reply"].proposals)
        st.html(f'<div class="review-item">{lines}</div>')
        if "answered" in message:
            st.html(f'<div class="soft">{message["answered"]}</div>')
            return
        answers = st.container(horizontal=True, key=f"proposal-answers-{index}")
        answers.button(
            "אשר", type="primary", width="stretch", key=f"approve-{index}",
            on_click=_approve, args=(index,),
        )  # fmt: skip
        answers.button(
            "ביטול", width="stretch", key=f"cancel-{index}", on_click=_cancel, args=(index,)
        )


def _show_table(table: pd.DataFrame, index: int) -> None:
    if list(table) == ["חודש", "סכום"]:  # one category over the year
        amounts = pd.Series(table["סכום"].tolist(), index=range(1, 13))
        chart = year_bars(amounts, None)
        chart.config.background = "transparent"
        st.altair_chart(chart, theme=None, key=f"chart-{index}")
        return
    st.html(f'<div class="answer-table">{"".join(map(_line, table.to_dict("records")))}</div>')


def _line(row: dict) -> str:
    """One row of a tool's table: what it is, a small second line, the amount.

    The panel is narrow. The other columns are in the agent's steps.
    """
    names = [row[name] for name in ("תיאור", "סוג מסמך", "קטגוריה") if row.get(name)]
    small = [row.get("בעיה"), names[1] if len(names) > 1 else row.get("סוג")]
    if "תאריך" in row:
        day = date.fromisoformat(row["תאריך"])
        small.append(f'<span class="num">{day.day}.{day.month}</span>')
    # In a summary every amount is positive and the direction is written.
    comes_in = row["כיוון"] == INCOME if "כיוון" in row else row["סכום"] > 0
    amount = money(abs(row["סכום"]), "strong", exact=True)
    return (
        f'<div><span>{escape(names[0])}<small>{" · ".join(filter(None, small))}</small></span>'
        f'{f"<b>+{amount}</b>" if comes_in else amount}</div>'
    )


def _show_message(message: dict, index: int) -> None:
    with st.chat_message(message["role"]):
        st.write(message["text"])
        reply: AgentReply | None = message.get("reply")
        if reply is None:
            return
        if reply.table is not None and len(reply.table):
            _show_table(reply.table, index)
        if reply.proposals:
            _show_proposals(message, index)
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
    models = load_model_settings().models

    with st.sidebar:
        with st.container(horizontal=True, vertical_alignment="center", key="agent-head"):
            st.html(f'<div class="agent-title">{icon("chat-circle-dots", "#FFC233")}הסוכן</div>')
            st.button("שיחה חדשה", key="new-chat", type="tertiary", on_click=_new_chat)

        _show_review(st.session_state.waiting)

        messages = st.container()
        for i, example in enumerate(EXAMPLES):
            st.button(
                example, key=f"example-{i}", width="stretch",
                on_click=_set_question, args=(example,),
            )  # fmt: skip
        typed = st.chat_input("שאלה לסוכן")
        with st.expander("הגדרות"):
            model = st.selectbox(
                "מודל", models, key="model", placeholder="עוד לא הוגדר מודל", disabled=not models
            )

        question = typed or st.session_state.pop("question", None)
        with messages:
            count = len(st.session_state.chat)
            for i, message in enumerate(st.session_state.chat):
                _show_message(message, i)
            if question:
                asked = {"role": "user", "text": question}
                _show_message(asked, count)
                answer = _answer(question, model)
                _show_message(answer, count + 1)
                st.session_state.chat += [asked, answer]


def open_agent_panel() -> None:
    """Streamlit can set only how the panel starts, so this presses its button."""
    count = st.session_state.panel_opened = st.session_state.get("panel_opened", 0) + 1
    st.html(
        f"""<script>/* {count}: a new text each time, so that it runs again */
        document.querySelector('[data-testid="stExpandSidebarButton"]')?.click();</script>""",
        unsafe_allow_javascript=True,
    )

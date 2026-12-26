"""Streamlit frontend for the Agentic Profile Matching API."""
import streamlit as st

from ui_client import API_URL, send_chat

st.set_page_config(page_title="Agentic Profile Matching")
st.title("Agentic Profile Matching")
st.caption(f"Connected to `{API_URL}`")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "session_id" not in st.session_state:
    st.session_state.session_id = None

with st.sidebar:
    st.button(
        "New conversation",
        on_click=lambda: (
            st.session_state.update(messages=[], session_id=None)
        ),
    )

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("trace"):
            with st.expander("Reasoning trace"):
                st.markdown("\n".join(f"- {step}" for step in message["trace"]))

if prompt := st.chat_input("Ask about candidates or paste a job description"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    try:
        reply, session_id, trace = send_chat(prompt, st.session_state.session_id)
    except RuntimeError as exc:
        st.error(str(exc))
    else:
        st.session_state.session_id = session_id
        st.session_state.messages.append({"role": "assistant", "content": reply, "trace": trace})
        with st.chat_message("assistant"):
            st.markdown(reply)
            if trace:
                with st.expander("Reasoning trace"):
                    st.markdown("\n".join(f"- {step}" for step in trace))

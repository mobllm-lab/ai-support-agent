"""
Streamlit chat UI for the support agent.
Sends each user message to the FastAPI /chat endpoint with a per-session
thread_id, and renders the conversation history.
Run from repo root: streamlit run app/ui/chat_app.py
"""
import os
import uuid

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000/chat")

st.set_page_config(page_title="Support Agent", page_icon="💬")
st.title("Support Agent")

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask a question about the docs..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Searching the docs..."):
            try:
                resp = requests.post(
                    API_URL,
                    json={"question": prompt, "thread_id": st.session_state.thread_id},
                    timeout=120,
                )
                resp.raise_for_status()
                answer = resp.json()["answer"]
            except Exception as e:
                answer = f"Error calling the API: {e}"
        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})

# frontend/streamlit_app.py
import uuid
import requests
import streamlit as st

API = "http://127.0.0.1:8000/api"

st.title("Nestwell Realty Assistant")

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "history" not in st.session_state:
    st.session_state.history = []
if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

if prompt := st.chat_input("Ask about properties, fees, or book a visit..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    answer = "Sorry, the assistant is temporarily unavailable."
    try:
        resp = requests.post(
            f"{API}/chat",
            json={
                "session_id": st.session_state.session_id,
                "message": prompt,
                "history": st.session_state.history,
            },
            timeout=90,
        )
        if resp.ok:
            answer = resp.json().get("answer", answer)
        else:
            answer = f"Backend error ({resp.status_code}): {resp.text[:300]}"
    except requests.exceptions.ConnectionError:
        answer = "Cannot reach FastAPI at http://127.0.0.1:8000. Is uvicorn running?"
    except Exception as e:
        answer = f"Unexpected error: {e}"

    with st.chat_message("assistant"):
        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
    st.session_state.history.append({"role": "user", "content": prompt})
    st.session_state.history.append({"role": "assistant", "content": answer})
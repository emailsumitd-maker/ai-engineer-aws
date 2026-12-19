"""The chat page. Start it with:  uv run streamlit run app/streamlit_app.py

Needs the API running (ch30/02_serve_offline.py, or your deployed address) and a token in the
API_TOKEN environment variable or in out/access_token.txt (saved by ch34/04_cognito_login.py).
All decisions live in aie/chatview.py; this file only draws.
"""
import os

import streamlit as st

from aie.chatview import CVE_ID, Api, Chat, friendly_error, load_token

st.set_page_config(page_title="CVE triage analyst", page_icon=":shield:")
st.title("CVE triage analyst")

# [snip:setup]
base_url = os.getenv("API_URL", "http://127.0.0.1:8000")
token = load_token()
if not token:
    st.error("No token found. Set API_TOKEN, or sign in with ch34/04_cognito_login.py.")
    st.stop()
api = Api(base_url, token)

if "chat" not in st.session_state:          # survives re-runs; lost when the tab is reloaded
    st.session_state.chat = Chat()
chat: Chat = st.session_state.chat

for message in chat.shown():                # draw the conversation so far, every time
    with st.chat_message(message["role"]):
        st.markdown(message["text"])
# [/snip]

# [snip:stream]
if chat.status == "running":
    with st.chat_message("assistant"):
        with st.status("Working on it...", expanded=True) as box:
            try:
                seen = len(chat.steps)
                for event in api.events(chat.run_id, chat.last_id):
                    chat.apply(*event)
                    for line in chat.steps[seen:]:
                        box.write(line)
                    seen = len(chat.steps)
                box.update(label="Finished" if chat.status == "done" else "Waiting for you",
                           state="complete")
            except Exception as exc:         # show a sentence, not a stack trace
                chat.status = "failed"
                box.update(label="Stopped", state="error")
                st.error(friendly_error(exc))
    st.rerun()
# [/snip]

# [snip:approve]
if chat.status == "waiting":
    with st.chat_message("assistant"):
        st.markdown(chat.question)
        yes, no = st.columns(2)
        decision = None
        if yes.button("Approve", type="primary"):
            decision = True
        if no.button("Reject"):
            decision = False
        if decision is not None:
            try:
                api.approve(chat.run_id, decision, os.getenv("USERNAME", "me"))
                chat.status = "running"
            except Exception as exc:
                st.error(friendly_error(exc))
            else:
                st.rerun()
# [/snip]

prompt = st.chat_input("A CVE id, for example CVE-2099-0001",
                       disabled=chat.status in ("running", "waiting"))
if prompt:
    cve_id = prompt.strip().upper()
    if not CVE_ID.match(cve_id):
        st.warning("That does not look like a CVE id (CVE-2099-0001).")
    else:
        try:
            chat.start(api.start(cve_id), cve_id)
        except Exception as exc:
            st.error(friendly_error(exc))
        else:
            st.rerun()

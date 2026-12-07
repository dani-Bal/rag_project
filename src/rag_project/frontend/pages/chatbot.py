from typing import TypedDict, cast
from urllib import response

import requests
import streamlit as st

from rag_project.config import get_settings

# Style definition of background and the page
st.markdown(
    """
<style>
/* Gradient Background */
.stApp {
    background:
        radial-gradient(circle at top right,
            rgba(0,229,255,0.30),
            transparent 40%),
        radial-gradient(circle at 20% 40%,
            rgba(0,229,255,0.25),
            transparent 25%),
        radial-gradient(circle at 70% 60%,
            rgba(0,229,255,0.15),
            transparent 20%),
        #081224;
}
</style>
""",
    unsafe_allow_html=True,
)

# Style definitions for the navigation bar
st.markdown(
    """
<style>
/* Sidebar */
[data-testid="stSidebar"] {
    background:
        radial-gradient(circle at bottom left,
            rgba(0,229,255,0.25),
            transparent 35%),
        radial-gradient(circle at 16% 15%,
            rgba(0,229,255,0.9),
            transparent 5%),
        #081224;
}
</style>
""",
    unsafe_allow_html=True,
)

# Style definition of the chat messages
st.markdown(
    """
<style>
[data-testid="stChatMessage"] {
    background: rgba(15,23,42,0.6);
    border: 2px solid rgba(0,229,255,0.25);
    border-radius: 10px;
    margin-bottom: 15px;
    box-shadow: 0 0 25px rgba(0,229,255,0.15);
    padding: 15px 20px 15px 20px;
}
</style>
""",
    unsafe_allow_html=True,
)

# Style definition of the user input box
st.markdown(
    """
<style>
[data-testid="stChatInput"] {
    background: rgba(15,23,42,0.6);
    border: 2px solid rgba(0,229,255,0.8);
    border-radius: 10px;
    box-shadow: 0 0 30px rgba(0,229,255,0.08);
}
</style>
""",
    unsafe_allow_html=True,
)

USER_AVATAR = ":material/person:"
ASSISTANT_AVATAR = ":material/database:"


class ChatMessage(TypedDict):
    role: str
    content: str


# button to swith back to main
st.page_link(
    "main.py",
    label="Click here to switch back to the start page",
    # icon="💬"
)

# Start of Chat
st.header("RAG Chatbot")

# Chat memory
if "messages" not in st.session_state:
    st.session_state.messages = []

messages: list[ChatMessage] = cast(
    list[ChatMessage],
    st.session_state["messages"],
)

# Write Chat memory
for msg in messages:
    avatar = USER_AVATAR if msg["role"] == "user" else ASSISTANT_AVATAR
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

# user input
user_input = st.chat_input("Ask something...")

if user_input:
    messages.append({"role": "user", "content": user_input})

    with st.chat_message("user", avatar=USER_AVATAR):
        st.markdown(user_input)

    # Send user input to backend
    response = requests.post(get_settings().API_URL_questions, json={"question": user_input})

    # Process the response
    if response.status_code == 200:
        data = response.json()
        reply = data.get("answer", "No answer received.")
        sources = data.get("sources", [])
        messages.append({"role": "assistant", "content": reply})
        messages.append({"role": "assistant", "content": f"Sources: {sources}"})
        with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
            st.markdown(reply)
            st.markdown(f"Sources: {sources}")

    else:
        reply = f"Fehler {response.status_code}: {response.text}"

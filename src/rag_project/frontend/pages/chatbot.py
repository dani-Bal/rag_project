from typing import TypedDict, cast
from urllib import response

import requests
import streamlit as st

from rag_project.config import get_settings
from rag_project.frontend.styles import apply_styles_chatbot, apply_styles_general

# button to swith back to main
st.page_link(
    "main.py",
    label="Click here to switch back to the start page",
    # icon="💬"
)

# Apply custom styles from styles.py file (background, title, chatbot)
apply_styles_general()
apply_styles_chatbot()

st.divider()

USER_AVATAR = ":material/person:"
ASSISTANT_AVATAR = ":material/database:"


class ChatMessage(TypedDict):
    role: str
    content: str


# Start of Chat
# Chat memory
if "messages" not in st.session_state:
    st.session_state.messages = []
if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None

if st.button("New chat"):
    st.session_state.messages = []
    st.session_state.conversation_id = None
    st.rerun()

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
    response = requests.post(
        get_settings().API_URL_questions,
        json={"question": user_input, "conversation_id": st.session_state.conversation_id},
    )

    # Process the response
    if response.status_code == 200:
        data = response.json()
        st.session_state.conversation_id = data.get("conversation_id")
        reply = data.get("answer", "No answer received.")
        sources = data.get("sources", [])
        messages.append({"role": "assistant", "content": reply})
        messages.append({"role": "assistant", "content": f"Sources: {sources}"})
        with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
            st.markdown(reply)
            st.markdown(f"Sources: {sources}")

    else:
        reply = f"Fehler {response.status_code}: {response.text}"

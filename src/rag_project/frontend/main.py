import streamlit as st

from rag_project.frontend.styles import apply_styles_general, apply_styles_main

st.set_page_config(
    page_title="RAG system",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Apply custom styles from styles.py file (background, title)
apply_styles_general()
apply_styles_main()

st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    ### Interact with the database
    Check or update the database of the RAG system.
    """)

    if st.button("To the database"):
        st.switch_page("pages/upload_documents.py")

with col2:
    st.markdown("""
    ### Chat with the Research Assistant
    Ask questions based on the uploaded documents.
    """)

    if st.button("Open Chatbot"):
        st.switch_page("pages/chatbot.py")

with col3:
    st.markdown("""
    ### Evaluation Dashboard
    Check the performance of the RAG system based on pre-defined experiments.
    """)

    if st.button("Evaluation Dashboard"):
        st.switch_page("pages/evaluation.py")

import streamlit as st

from rag_project.frontend.styles import apply_styles

st.set_page_config(
    page_title="RAG system",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Apply custom styles from styles.py file (background, title)
apply_styles()

st.markdown(
    """
    <div class="hero-title">
        <h1>RAG Research Assistant</h1>
        <p>Upload documents and ask questions.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Style definition for sidebar
st.markdown(
    """
<style>
/* Sidebar */
[data-testid="stSidebar"] {
    background:
        radial-gradient(circle at bottom left,
            rgba(0,229,255,0.25),
            transparent 35%),
        radial-gradient(circle at 16% 11%,
            rgba(0,229,255,0.9),
            transparent 5%),
        #081224;
}
</style>
""",
    unsafe_allow_html=True,
)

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

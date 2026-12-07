import streamlit as st

st.set_page_config(
    page_title="RAG system",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
.hero-title {
    text-align: center;
    padding-top: 20px;
    padding-bottom: 5px;
}
.hero-title h1 {
    font-size: 4rem;
    font-weight: 800;
    margin-bottom: 5px;

    background: linear-gradient(
        90deg,
        #FFFFFF,
        #00E5FF
    );

    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero-title p {
    font-size: 1.2rem;
    color: #94A3B8;
    margin-bottom: 0;
}

</style>

<div class="hero-title">
    <h1>RAG Research Assistant</h1>
    <p>Upload documents and ask questions.</p>
</div>
""",
    unsafe_allow_html=True,
)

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
    ### Upload documents
    Set up or update the database of the RAG system.
    """)

    if st.button("Upload documents"):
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

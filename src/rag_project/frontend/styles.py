import streamlit as st


def apply_styles_general() -> None:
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


def apply_styles_main() -> None:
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

    <div class="hero-title">
            <h1>RAG Research Assistant</h1>
            <p>Upload documents and ask questions.</p>
    </div>
    """,
        unsafe_allow_html=True,
    )


def apply_styles_chatbot() -> None:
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

    [data-testid="stChatMessage"] {
        background: rgba(15,23,42,0.6);
        border: 2px solid rgba(0,229,255,0.25);
        border-radius: 10px;
        margin-bottom: 15px;
        box-shadow: 0 0 25px rgba(0,229,255,0.15);
        padding: 15px 20px 15px 20px;
    }

    [data-testid="stChatInput"] {
        background: rgba(15,23,42,0.6);
        border: 2px solid rgba(0,229,255,0.8);
        border-radius: 10px;
        box-shadow: 0 0 30px rgba(0,229,255,0.08);
    }
    </style>

    <div class="hero-title">
        <h1>RAG AI Chatbot</h1>
        <p>Ask questions based on the uploaded documents.</p>
    </div>
    """,
        unsafe_allow_html=True,
    )


def apply_styles_upload_documents() -> None:
    st.markdown(
        """
    <style>
    /* Sidebar */
    [data-testid="stSidebar"] {
        background:
            radial-gradient(circle at bottom left,
                rgba(0,229,255,0.25),
                transparent 35%),
            radial-gradient(circle at 16% 23%,
                rgba(0,229,255,0.9),
                transparent 5%),
            #081224;
    }

    [data-testid="stFileUploader"] {
        background: rgba(15,23,42,0.6);
        border: 2px solid rgba(0,229,255,0.25);
        border-radius: 10px;
        padding: 20px;
        box-shadow: 0 0 25px rgba(0,229,255,0.15);
        backdrop-filter: blur(15px);
    }

    /* Hover-Effekt */
    [data-testid="stFileUploader"]:hover {
        border-color: rgba(0,229,255,0.6);
        box-shadow: 0 0 35px rgba(0,229,255,0.25);
    }

    </style>

    <div class="hero-title">
        <h1>Database of the RAG system</h1>
        <p>Upload documents and check which documents are in the database.</p>
    </div>
    """,
        unsafe_allow_html=True,
    )


def apply_styles_evaluation() -> None:
    st.markdown(
        """
    <style>
    /* Sidebar */
    [data-testid="stSidebar"] {
        background:
            radial-gradient(circle at bottom left,
                rgba(0,229,255,0.25),
                transparent 35%),
            radial-gradient(circle at 16% 19%,
                rgba(0,229,255,0.9),
                transparent 5%),
            #081224;
    }
    </style>

    <div class="hero-title">
        <h1>RAG Evaluation Dashboard</h1>
        <p>Check the performance of the RAG system based on pre-defined experiments.</p>
    </div>
    """,
        unsafe_allow_html=True,
    )

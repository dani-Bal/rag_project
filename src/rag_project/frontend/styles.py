import streamlit as st


def apply_styles() -> None:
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

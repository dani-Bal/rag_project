import pandas as pd
import streamlit as st

st.set_page_config(page_title="RAG Evaluation", page_icon="📊", layout="wide")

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
        radial-gradient(circle at 16% 19%,
            rgba(0,229,255,0.9),
            transparent 5%),
        #081224;
}
</style>
""",
    unsafe_allow_html=True,
)

# --------------------------------------------------
# Examplary data for demonstration purposes
# --------------------------------------------------

precision = 0.80
recall = 0.75
faithfulness = 0.93
correctness = 0.90

retrieved_chunks = 10
relevant_chunks = 8
all_relevant_chunks = 12

latency_total = 2.1
latency_retrieval = 0.35
latency_llm = 1.60

prompt_tokens = 2500
completion_tokens = 500
total_tokens = prompt_tokens + completion_tokens
cost = 0.012

# --------------------------------------------------
# Header
# --------------------------------------------------

# button to swith back to main
st.page_link(
    "main.py",
    label="Click here to switch back to the start page",
    # icon="💬"
)

st.title("📊 RAG Evaluation Dashboard")

st.divider()

# --------------------------------------------------
# Executive Summary
# --------------------------------------------------

st.header("📌 Executive Summary")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Precision", f"{precision:.0%}")
col2.metric("Recall", f"{recall:.0%}")
col3.metric("Faithfulness", f"{faithfulness:.0%}")
col4.metric("Correctness", f"{correctness:.0%}")

st.divider()

# --------------------------------------------------
# Retrieval Analyse
# --------------------------------------------------

st.header("🔍 Retrieval Analysis")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Found chunks", retrieved_chunks)
col2.metric("Relevant chunks", relevant_chunks)
col3.metric("Documents", 3)
col4.metric("Precision", f"{precision:.0%}")

# --------------------------------------------------
# Sources used
# --------------------------------------------------

st.subheader("📄 Used documents")

source_df = pd.DataFrame(
    {
        "Document": ["Handbuch.pdf", "API_Dokumentation.pdf", "RAG_Leitfaden.pdf"],
        "Used chunks": [4, 3, 3],
    }
)

st.dataframe(source_df, width="stretch", hide_index=True)

# --------------------------------------------------
# Retrieval results
# --------------------------------------------------

st.subheader("🎯 Top Retrieval Results")

retrieval_df = pd.DataFrame(
    {
        "Rank": [1, 2, 3, 4, 5],
        "Document": [
            "Handbuch.pdf",
            "API_Dokumentation.pdf",
            "Handbuch.pdf",
            "RAG_Leitfaden.pdf",
            "API_Dokumentation.pdf",
        ],
        "Chunk": [18, 7, 9, 5, 11],
        "Score": [0.93, 0.91, 0.89, 0.87, 0.84],
    }
)

st.dataframe(retrieval_df, width="stretch", hide_index=True)

# --------------------------------------------------
# Chunk Analysis
# --------------------------------------------------

st.subheader("🧩 Chunk Analysis")

for i in range(1, 4):
    with st.expander(f"Chunk {i}"):
        st.write("Here will be the actual chunk text displayed later.")

        st.write("Score: 0.91")

        st.write("Document: Handbuch.pdf")

st.divider()

# --------------------------------------------------
# Precision & Recall
# --------------------------------------------------

st.header("📈 Retrieval Quality")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Precision")

    st.metric("Precision", f"{precision:.2f}")

    st.write(
        f"""
        Found chunks: {retrieved_chunks}

        Relevant chunks: {relevant_chunks}

        Precision =
        {relevant_chunks}/{retrieved_chunks}
        """
    )

with col2:
    st.subheader("Recall")

    st.metric("Recall", f"{recall:.2f}")

    st.write(
        f"""
        Found relevant chunks:
        {relevant_chunks}

        overall relevant chunks:
        {all_relevant_chunks}

        Recall =
        {relevant_chunks}/{all_relevant_chunks}
        """
    )

st.divider()

# --------------------------------------------------
# Ranking Quality
# --------------------------------------------------

st.header("🏆 Ranking Quality")

ranking_df = pd.DataFrame(
    {"Position": [1, 2, 3, 4, 5], "Relevant?": ["✅", "✅", "✅", "❌", "✅"]}
)

st.dataframe(ranking_df, width="stretch", hide_index=True)

st.metric(
    "Normalized Discounted Cumulative Gain (nDCG; Rewards highly relevant documents appearing earlier in results.)",
    0.91,
)

st.divider()

# --------------------------------------------------
# Faithfulness
# --------------------------------------------------

st.header("✅ Faithfulness")

st.metric("Faithfulness Score", f"{faithfulness:.0%}")

st.progress(faithfulness)

st.info(
    """
    Part of response which can be supported by the retrieved chunks.
    """
)

# --------------------------------------------------
# Sources Mapping
# --------------------------------------------------

st.subheader("📚 Sources Mapping")

faithfulness_df = pd.DataFrame(
    {
        "Part of response": [
            "Retrieval bezeichnet ...",
            "Chunks werden ...",
            "Embeddings dienen ...",
        ],
        "Source": ["Handbuch.pdf", "Handbuch.pdf", "API_Dokumentation.pdf"],
    }
)

st.dataframe(faithfulness_df, width="stretch", hide_index=True)

# --------------------------------------------------
# Correctness
# --------------------------------------------------

st.subheader("🎓 Correctness")

st.metric("Answer Quality", f"{correctness:.0%}")

st.success("The answer was evaluated as correct.")

st.divider()

# --------------------------------------------------
# Latency
# --------------------------------------------------

st.header("⏱️ Latency")

latency_df = pd.DataFrame(
    {
        "Phase": ["Retrieval", "Prompt Build", "LLM Call"],
        "Seconds": [latency_retrieval, 0.15, latency_llm],
    }
)

st.bar_chart(latency_df.set_index("Phase"))

st.metric("Overall Latency", f"{latency_total:.2f}s")

st.divider()

# --------------------------------------------------
# Costs
# --------------------------------------------------

st.header("💸 Costs")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Prompt Tokens", prompt_tokens)
col2.metric("Completion Tokens", completion_tokens)
col3.metric("Total Tokens", total_tokens)
col4.metric("Costs (€)", f"{cost:.4f}")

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
        radial-gradient(circle at 16% 23%,
            rgba(0,229,255,0.9),
            transparent 5%),
        #081224;
}
</style>
""",
    unsafe_allow_html=True,
)

# Style definitions for the upload section
st.markdown(
    """
<style>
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
""",
    unsafe_allow_html=True,
)

# button to swith back to main
st.page_link(
    "main.py",
    label="Click here to switch back to the start page",
    # icon="💬"
)

# Upload functionality
# Create a button for upload
st.header("Upload of files")

uploaded_file = st.file_uploader("Choose a file", type=["txt", "pdf", "docx", "md"])

# Upload the chosen file
if uploaded_file is not None:
    st.write("Chosen file:", uploaded_file.name)
    uploadButton: bool = st.button("Upload file")
    if uploadButton and uploaded_file is not None:
        # If a file is uploaded, send it to the backend
        files = {
            "file": (
                uploaded_file.name,
                uploaded_file.getvalue(),
                uploaded_file.type,
            )
        }

        response = requests.post(get_settings().API_URL_upload, files=files)
        st.write("Button clicked")
        st.write("Status Code:", response.status_code)
        st.write("Response Text:", response.text)

        if response.status_code == 201:
            data = response.json()
            st.success("Datei erfolgreich hochgeladen!")
            st.json(data)

        elif response.status_code == 400:
            st.error("Die Datei ist leer.")

        elif response.status_code == 413:
            st.error("Die Datei ist zu groß.")

        elif response.status_code == 415:
            st.error(response.json()["detail"])

        else:
            st.error(f"Fehler ({response.status_code}): {response.text}")

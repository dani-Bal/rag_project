from urllib import response

import pandas as pd
import requests
import streamlit as st

from rag_project.config import get_settings
from rag_project.frontend.styles import apply_styles_general, apply_styles_upload_documents

# button to swith back to main
st.page_link(
    "main.py",
    label="Click here to switch back to the start page",
    # icon="💬"
)

# Apply custom styles from styles.py file (background, title)
apply_styles_general()
apply_styles_upload_documents()

st.divider()

# Upload functionality
# Create a button for upload
uploaded_file = st.file_uploader(
    "Choose a file to be uploaded in the database", type=["txt", "pdf", "docx", "md"]
)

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

# Check which documents are in the database
database_button: bool = st.button("Check which documents are in the database")
if database_button:
    response = requests.get(get_settings().api_url_documents)

    if response.status_code == 200:
        data = response.json()
        df = pd.DataFrame(
            [{"ID": document["id"], "Name": document["filename"]} for document in data]
        )
        st.dataframe(df, hide_index=True)

    else:
        st.error(f"Fehler ({response.status_code}): {response.text}")

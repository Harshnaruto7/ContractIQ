
import streamlit as st
from pdf_extractor import extract_text_from_pdf

st.title("ContractIQ")

st.write("Your PDF Contract Analysis Workspace")

uploaded_file = st.file_uploader(
    "Choose a PDF file",
    type=["pdf"]
)

if uploaded_file is not None:
    st.success("PDF uploaded successfully!")
    extracted_pages = extract_text_from_pdf(uploaded_file)
    for page in extracted_pages:
        with st.expander(f"Page {page['page']}", expanded=False):
            st.text(page["text"])
            
    
     


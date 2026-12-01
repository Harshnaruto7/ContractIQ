
import streamlit as st
import re
import html

from pdf_extractor import extract_text_from_pdf


def find_matching_contexts(page_text, keyword):

    paragraphs = [
        paragraph.strip()
        for paragraph in re.split(r"\n\s*\n", page_text)
        if paragraph.strip()
    ]

    if len(paragraphs) == 1:
        paragraphs = re.split(
            r"(?<=[.!?])\s+(?=[A-Z0-9])",
            page_text.replace("\n", " ")
        )

    matching_contexts = []

    for paragraph in paragraphs:

        if keyword.lower() in paragraph.lower():
            matching_contexts.append(paragraph.strip())

    return matching_contexts


def create_context_preview(text, keyword, context_chars=90):

    match = re.search(
        re.escape(keyword),
        text,
        flags=re.IGNORECASE
    )

    if not match:
        return text

    start = max(0, match.start() - context_chars)
    end = min(len(text), match.end() + context_chars)

    preview = text[start:end].strip()

    if start > 0:
        preview = "..." + preview

    if end < len(text):
        preview = preview + "..."

    return preview


st.title("ContractIQ")

st.write("Your PDF Contract Analysis Workspace")

uploaded_file = st.file_uploader(
    "Choose a PDF file",
    type=["pdf"]
)

if uploaded_file is not None:

    st.success("PDF uploaded successfully!")

    extracted_pages = extract_text_from_pdf(uploaded_file)

    st.subheader("Search within document")

    search_keyword = st.text_input(
        "Enter a keyword to search",
        placeholder="e.g. Eligibility, Deadline, NAICS"
    )

    if search_keyword.strip():

        search_results = []

        for page in extracted_pages:

            contexts = find_matching_contexts(
                page["text"],
                search_keyword.strip()
            )

            for context in contexts:

                search_results.append({
                    "page": page["page"],
                    "text": context
                })

        if search_results:

            st.success(
                f"{len(search_results)} matching results found!"
            )

            for index, result in enumerate(search_results, start=1):

                st.markdown(f"**Result {index}**")

                preview = create_context_preview(
                    result["text"],
                    search_keyword.strip()
                )

                escaped_text = html.escape(preview)
                escaped_keyword = html.escape(search_keyword.strip())

                highlighted_text = re.sub(
                    re.escape(escaped_keyword),
                    lambda match: f"<mark>{match.group(0)}</mark>",
                    escaped_text,
                    flags=re.IGNORECASE
                )

                st.markdown(
                    highlighted_text,
                    unsafe_allow_html=True
                )

                col1, col2 = st.columns([3, 1])

                with col1:
                    st.caption(f"Page {result['page']}")

                with col2:

                    if st.button(
                        "Jump to page",
                        key=f"jump_{index}"
                    ):

                        st.session_state["target_page"] = result["page"]

                        st.rerun()

                st.divider()

        else:

            st.warning("No matching results found.")

    st.subheader("All PDF Pages")

    target_page = st.session_state.get("target_page")

    for page in extracted_pages:

        with st.expander(
            f"Page {page['page']}",
            expanded=(page["page"] == target_page)
        ):

            st.text(page["text"])

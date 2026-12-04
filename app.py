
import streamlit as st
import re
import html
import hashlib

from pdf_extractor import extract_text_from_pdf

from database.db import (
    init_db,
    load_pointers,
    save_extraction_history,
    save_document,
    list_documents,
    get_document
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="ContractIQ",
    page_icon="📑",
    layout="wide"
)


# --------------------------------------------------
# PREDEFINED POINTERS AND SEARCH KEYWORDS
# --------------------------------------------------

DEFAULT_POINTERS = {
    "Contract Title": [
        "solicitation title",
        "contract title",
        "project title",
        "opportunity title",
        "subject"
    ],

    "Issuing Organization": [
        "issued by",
        "issuing agency",
        "issuing organization",
        "department",
        "agency",
        "office"
    ],

    "Scope of Work": [
        "scope of work",
        "statement of work",
        "scope",
        "purpose",
        "description of work",
        "requirements"
    ],

    "Submission Deadline": [
        "submission deadline",
        "response deadline",
        "due date",
        "closing date",
        "proposal due",
        "response date",
        "deadline"
    ],

    "NAICS Code": [
        "naics code",
        "naics",
        "north american industry classification system"
    ],

    "Eligibility Requirements": [
        "eligibility",
        "eligible",
        "eligible vendors",
        "who may respond",
        "small business",
        "set aside"
    ],

    "Qualifications": [
        "qualifications",
        "experience",
        "past performance",
        "technical capability",
        "certifications",
        "minimum requirements"
    ],

    "Deliverables": [
        "deliverables",
        "delivery requirements",
        "products to be delivered",
        "services to be provided",
        "work products"
    ],

    "Risks": [
        "risks",
        "risk factors",
        "potential challenges",
        "limitations",
        "constraints"
    ]
}


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

init_db(DEFAULT_POINTERS)

# Load predefined and custom pointers from SQLite
POINTER_KEYWORDS = load_pointers()

PREDEFINED_POINTERS = list(POINTER_KEYWORDS.keys())


# --------------------------------------------------
# POINTER ICONS
# --------------------------------------------------

POINTER_ICONS = {
    "Contract Title": "🏷️",
    "Issuing Organization": "🏛️",
    "Scope of Work": "🧭",
    "Submission Deadline": "⏰",
    "NAICS Code": "🔢",
    "Eligibility Requirements": "✅",
    "Qualifications": "🎓",
    "Deliverables": "📦",
    "Risks": "⚠️"
}


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def get_paragraphs(page_text):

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

    return paragraphs


def find_matching_contexts(page_text, keyword):

    matching_contexts = []

    for paragraph in get_paragraphs(page_text):

        if keyword.lower() in paragraph.lower():
            matching_contexts.append(paragraph.strip())

    return matching_contexts


def extract_pointer_information(extracted_pages, selected_pointers):

    extraction_results = []

    for pointer in selected_pointers:

        keywords = POINTER_KEYWORDS.get(pointer, [])

        matches = []

        for page in extracted_pages:

            paragraphs = get_paragraphs(page["text"])

            for paragraph in paragraphs:

                matched_keywords = [
                    keyword
                    for keyword in keywords
                    if keyword.lower() in paragraph.lower()
                ]

                if matched_keywords:

                    matches.append({
                        "page": page["page"],
                        "text": paragraph,
                        "keywords": matched_keywords
                    })

        # Remove duplicate contexts
        unique_matches = []
        seen = set()

        for match in matches:

            key = (
                match["page"],
                match["text"].lower()
            )

            if key not in seen:

                seen.add(key)
                unique_matches.append(match)

        extraction_results.append({
            "pointer": pointer,
            "matches": unique_matches
        })

    return extraction_results


def create_context_preview(text, keyword, context_chars=150):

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


def highlight_keywords(text, keywords):
    """Escape text and wrap every keyword occurrence in <mark>."""

    escaped_text = html.escape(text)

    cleaned = sorted(
        {keyword for keyword in keywords if keyword},
        key=len,
        reverse=True
    )

    if not cleaned:
        return escaped_text

    pattern = "|".join(
        re.escape(html.escape(keyword))
        for keyword in cleaned
    )

    return re.sub(
        pattern,
        lambda match: f"<mark>{match.group(0)}</mark>",
        escaped_text,
        flags=re.IGNORECASE
    )


def highlight_keyword(text, keyword):

    return highlight_keywords(text, [keyword])


def render_result_text(highlighted_html):

    st.markdown(
        f'<div class="result-text">{highlighted_html}</div>',
        unsafe_allow_html=True
    )


def section_header(icon, title, description):

    st.markdown(
        f"""
        <div class="section-head">
            <div class="section-icon">{icon}</div>
            <div>
                <div class="section-title">{title}</div>
                <div class="section-description">{description}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def go_to_page(page_number):

    st.session_state["target_page"] = page_number
    st.session_state["pending_section"] = "📄 Document"
    st.rerun()


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown(
    """
    <style>

    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    :root {
        --accent: #6366f1;
        --accent-2: #8b5cf6;
        --accent-soft: rgba(99, 102, 241, 0.12);
        --border: rgba(128, 128, 128, 0.22);
        --muted: rgba(128, 128, 128, 0.95);
        --card-bg: rgba(128, 128, 128, 0.06);
    }

    html, body, [class*="css"], .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont,
                     'Segoe UI', sans-serif;
    }

    #MainMenu, footer {
        visibility: hidden;
    }

    .block-container {
        max-width: 1180px;
        padding-top: 4.5rem;
        padding-bottom: 4rem;
    }

    /* ---------- Hero ---------- */

    .hero {
        position: relative;
        overflow: hidden;
        padding: 30px 34px;
        border-radius: 20px;
        color: #ffffff;
        background:
            radial-gradient(circle at 85% 20%,
                rgba(255, 255, 255, 0.22), transparent 45%),
            linear-gradient(135deg, #4f46e5 0%, #7c3aed 55%, #c026d3 120%);
        box-shadow: 0 18px 40px -18px rgba(99, 102, 241, 0.65);
        margin-bottom: 26px;
    }

    .hero-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        flex-wrap: wrap;
    }

    .hero-title {
        font-size: 2.2rem;
        font-weight: 800;
        letter-spacing: -1px;
        line-height: 1.1;
        margin: 0;
    }

    .hero-subtitle {
        margin-top: 8px;
        font-size: 1rem;
        opacity: 0.88;
        font-weight: 400;
    }

    .hero-pill {
        background: rgba(255, 255, 255, 0.18);
        border: 1px solid rgba(255, 255, 255, 0.35);
        backdrop-filter: blur(6px);
        padding: 6px 14px;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 1.4px;
    }

    /* ---------- Section headers ---------- */

    .section-head {
        display: flex;
        align-items: center;
        gap: 14px;
        margin: 4px 0 22px 0;
    }

    .section-icon {
        width: 46px;
        height: 46px;
        border-radius: 14px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.35rem;
        background: var(--accent-soft);
        border: 1px solid rgba(99, 102, 241, 0.3);
    }

    .section-title {
        font-size: 1.45rem;
        font-weight: 700;
        letter-spacing: -0.4px;
        line-height: 1.2;
    }

    .section-description {
        color: var(--muted);
        font-size: 0.9rem;
        margin-top: 2px;
    }

    /* ---------- Containers / cards ---------- */

    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 16px;
        border-color: var(--border);
        transition: border-color 0.2s ease, box-shadow 0.2s ease,
                    transform 0.2s ease;
    }

    div[data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: rgba(99, 102, 241, 0.45);
        box-shadow: 0 10px 28px -16px rgba(99, 102, 241, 0.55);
    }

    /* ---------- Metrics ---------- */

    div[data-testid="stMetric"] {
        background: var(--card-bg);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 10px 16px;
    }

    div[data-testid="stMetricLabel"] p {
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: var(--muted);
    }

    div[data-testid="stMetricValue"] {
        font-weight: 700;
    }

    /* ---------- File uploader ---------- */

    section[data-testid="stFileUploaderDropzone"] {
        border: 2px dashed rgba(99, 102, 241, 0.45);
        border-radius: 18px;
        background: var(--accent-soft);
        padding: 26px;
        transition: all 0.2s ease;
    }

    section[data-testid="stFileUploaderDropzone"]:hover {
        border-color: var(--accent);
        background: rgba(99, 102, 241, 0.18);
    }

    /* ---------- Navigation ---------- */

    div[data-testid="stRadio"] div[role="radiogroup"] {
        gap: 8px;
        background: var(--card-bg);
        border: 1px solid var(--border);
        padding: 6px;
        border-radius: 14px;
        width: fit-content;
    }

    div[data-testid="stRadio"] label[data-baseweb="radio"] {
        padding: 8px 20px;
        border-radius: 10px;
        margin: 0;
        cursor: pointer;
        transition: background 0.15s ease;
    }

    div[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child {
        display: none;
    }

    div[data-testid="stRadio"] label[data-baseweb="radio"] p {
        font-weight: 600;
        font-size: 0.92rem;
    }

    div[data-testid="stRadio"] label[data-baseweb="radio"]:hover {
        background: var(--accent-soft);
    }

    div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
        background: linear-gradient(135deg, var(--accent), var(--accent-2));
        box-shadow: 0 6px 16px -6px rgba(99, 102, 241, 0.8);
    }

    div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) p {
        color: #ffffff;
    }

    /* ---------- Buttons ---------- */

    .stButton > button {
        border-radius: 12px;
        font-weight: 600;
        border: 1px solid var(--border);
        padding: 0.55rem 1.1rem;
        transition: all 0.18s ease;
    }

    .stButton > button:hover {
        border-color: var(--accent);
        color: var(--accent);
        transform: translateY(-1px);
    }

    .stButton > button[kind="primary"] {
        border: none;
        color: #ffffff;
        background: linear-gradient(135deg, var(--accent), var(--accent-2));
        box-shadow: 0 10px 22px -10px rgba(99, 102, 241, 0.9);
    }

    .stButton > button[kind="primary"]:hover {
        color: #ffffff;
        filter: brightness(1.08);
        box-shadow: 0 14px 26px -10px rgba(99, 102, 241, 1);
    }

    /* ---------- Inputs ---------- */

    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div {
        border-radius: 12px;
    }

    /* ---------- Result content ---------- */

    .result-head {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        margin-bottom: 6px;
    }

    .result-title {
        font-size: 1.15rem;
        font-weight: 700;
        letter-spacing: -0.3px;
    }

    .badge {
        display: inline-block;
        padding: 3px 11px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
        letter-spacing: 0.2px;
        white-space: nowrap;
    }

    .badge-page {
        background: var(--accent-soft);
        color: var(--accent);
        border: 1px solid rgba(99, 102, 241, 0.3);
    }

    .badge-success {
        background: rgba(34, 197, 94, 0.14);
        color: #22c55e;
        border: 1px solid rgba(34, 197, 94, 0.35);
    }

    .badge-warning {
        background: rgba(245, 158, 11, 0.14);
        color: #f59e0b;
        border: 1px solid rgba(245, 158, 11, 0.35);
    }

    .match-label {
        font-size: 0.8rem;
        font-weight: 600;
        color: var(--muted);
        text-transform: uppercase;
        letter-spacing: 0.8px;
    }

    .result-text {
        line-height: 1.75;
        font-size: 0.95rem;
        padding: 12px 16px;
        margin: 8px 0 10px 0;
        border-left: 3px solid var(--accent);
        background: var(--card-bg);
        border-radius: 0 10px 10px 0;
        word-wrap: break-word;
    }

    mark {
        background-color: #fde68a;
        color: #1f2937;
        padding: 1px 5px;
        border-radius: 4px;
        font-weight: 600;
    }

    .empty-note {
        color: var(--muted);
        font-size: 0.9rem;
        padding: 6px 2px;
    }

    /* ---------- Welcome / empty state ---------- */

    .welcome-title {
        font-size: 1.9rem;
        font-weight: 800;
        letter-spacing: -0.8px;
        margin-bottom: 4px;
    }

    .welcome-text {
        color: var(--muted);
        font-size: 1rem;
        margin-bottom: 26px;
    }

    .feature-icon {
        width: 52px;
        height: 52px;
        border-radius: 16px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.5rem;
        background: var(--accent-soft);
        border: 1px solid rgba(99, 102, 241, 0.3);
        margin-bottom: 14px;
    }

    .feature-title {
        font-size: 1.1rem;
        font-weight: 700;
        margin-bottom: 4px;
    }

    .feature-text {
        color: var(--muted);
        font-size: 0.9rem;
        line-height: 1.55;
    }

    /* ---------- Expanders ---------- */

    div[data-testid="stExpander"] {
        border-radius: 14px;
        border-color: var(--border);
        margin-bottom: 8px;
    }

    div[data-testid="stExpander"] summary p {
        font-weight: 600;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# APPLICATION HEADER
# --------------------------------------------------

st.markdown(
    """
    <div class="hero">
        <div class="hero-top">
            <div>
                <div class="hero-title">📑 ContractIQ</div>
                <div class="hero-subtitle">
                    Your intelligent contract and tender analysis workspace
                </div>
            </div>
            <div class="hero-pill">DOCUMENT ANALYZER</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# PDF UPLOAD
# --------------------------------------------------

uploaded_file = st.file_uploader(
    "📂 Upload a contract or tender PDF",
    type=["pdf"],
    help="Upload a PDF document to begin analysing it."
)


if uploaded_file is not None:

    # Get complete PDF content as bytes
    pdf_bytes = uploaded_file.getvalue()

    # Extract text from the uploaded PDF
    extracted_pages = extract_text_from_pdf(uploaded_file)

    # Calculate document metadata
    total_pages = len(extracted_pages)

    file_size = uploaded_file.size / (1024 * 1024)

    combined_text = " ".join(
        page["text"] for page in extracted_pages
    )

    word_count = len(combined_text.split())

    character_count = len(combined_text)

    # Generate SHA-256 fingerprint
    content_hash = hashlib.sha256(pdf_bytes).hexdigest()

    # Save document only when its content changes
    if st.session_state.get("saved_document_hash") != content_hash:

        document_id = save_document(
            document_name=uploaded_file.name,
            pdf_bytes=pdf_bytes,
            file_size_mb=file_size,
            total_pages=total_pages,
            word_count=word_count,
            character_count=character_count
        )

        st.session_state["saved_document_hash"] = content_hash
        st.session_state["saved_document_id"] = document_id

        st.success(
            f"Document saved successfully! Document ID: {document_id}"
        )

    else:

        document_id = st.session_state["saved_document_id"]


    # --------------------------------------------------
    # DOCUMENT INFORMATION
    # --------------------------------------------------

    with st.container(border=True):

        col1, col2, col3 = st.columns([3, 1, 1])

        with col1:

            st.markdown("### 📄 " + uploaded_file.name)

            st.caption("✔ Uploaded and registered in Document Manager")

        with col2:

            st.metric("Total Pages", total_pages)

        with col3:

            st.metric("File Size", f"{file_size:.2f} MB")


    st.write("")


    # --------------------------------------------------
    # CONTROLLED WORKSPACE NAVIGATION
    # --------------------------------------------------

    if "active_section" not in st.session_state:
        st.session_state["active_section"] = "🎯 Extract"

    if "pending_section" in st.session_state:

        st.session_state["active_section"] = (
            st.session_state.pop("pending_section")
        )

    section = st.radio(
        "Workspace",
        [
            "🎯 Extract",
            "🔎 Search",
            "📄 Document",
            "🗂️ Documents"
        ],
        horizontal=True,
        label_visibility="collapsed",
        key="active_section"
    )

    st.write("")


    # --------------------------------------------------
    # EXTRACT SECTION
    # --------------------------------------------------

    if section == "🎯 Extract":

        section_header(
            "🎯",
            "Information Extraction",
            "Choose the information you want ContractIQ to find "
            "inside your document."
        )

        selected_pointers = st.multiselect(
            "Select information fields",
            options=PREDEFINED_POINTERS,
            format_func=lambda pointer: (
                f"{POINTER_ICONS.get(pointer, '📌')}  {pointer}"
            ),
            placeholder="Choose one or more fields...",
        )

        if selected_pointers:

            st.caption(
                f"{len(selected_pointers)} information fields selected"
            )

            if st.button(
                "⚡ Extract Selected Information",
                type="primary",
                use_container_width=True
            ):

                # Generate extraction results
                new_results = extract_pointer_information(
                    extracted_pages,
                    selected_pointers
                )

                # Store results in Streamlit session state
                st.session_state["extraction_results"] = new_results

                # Store selected pointers
                st.session_state["last_selected_pointers"] = (
                    selected_pointers
                )

                # Store document name
                st.session_state["extraction_document"] = (
                    uploaded_file.name
                )

                # Save extraction history in SQLite
                history_id = save_extraction_history(
                    document_name=uploaded_file.name,
                    file_size_mb=file_size,
                    total_pages=total_pages,
                    selected_pointers=selected_pointers,
                    results=new_results
                )

                # Store database history ID
                st.session_state["extraction_history_id"] = history_id

                st.success(
                    f"Extraction saved successfully! "
                    f"History ID: {history_id}"
                )


            # Display extraction results

            if (
                "extraction_results" in st.session_state
                and st.session_state.get("extraction_document")
                == uploaded_file.name
            ):

                st.write("")

                st.markdown(
                    '<div class="result-title">📋 Extraction Results</div>',
                    unsafe_allow_html=True
                )

                st.write("")

                for result in st.session_state["extraction_results"]:

                    matches = result["matches"]

                    icon = POINTER_ICONS.get(result["pointer"], "📌")

                    with st.container(border=True):

                        if matches:

                            badge = (
                                f'<span class="badge badge-success">'
                                f'{len(matches)} matches</span>'
                            )

                        else:

                            badge = (
                                '<span class="badge badge-warning">'
                                'Not found</span>'
                            )

                        st.markdown(
                            f"""
                            <div class="result-head">
                                <div class="result-title">
                                    {icon} {html.escape(result['pointer'])}
                                </div>
                                {badge}
                            </div>
                            """,
                            unsafe_allow_html=True
                        )

                        if matches:

                            for index, match in enumerate(matches, start=1):

                                keywords = match.get("keywords", [])

                                preview = create_context_preview(
                                    match["text"],
                                    keywords[0] if keywords else "",
                                    context_chars=300
                                ) if keywords else match["text"]

                                st.markdown(
                                    f'<span class="match-label">'
                                    f'Match {index}</span> &nbsp; '
                                    f'<span class="badge badge-page">'
                                    f'Page {match["page"]}</span>',
                                    unsafe_allow_html=True
                                )

                                render_result_text(
                                    highlight_keywords(preview, keywords)
                                )

                                if st.button(
                                    "Open page →",
                                    key=(
                                        f"extract_{result['pointer']}_"
                                        f"{index}"
                                    )
                                ):

                                    go_to_page(match["page"])

                        else:

                            st.markdown(
                                '<div class="empty-note">'
                                'Not found in the document using the '
                                'current keyword rules.'
                                '</div>',
                                unsafe_allow_html=True
                            )

        else:

            st.info(
                "Select at least one information field to begin.",
                icon="👆"
            )


    # --------------------------------------------------
    # SEARCH SECTION
    # --------------------------------------------------

    elif section == "🔎 Search":

        section_header(
            "🔎",
            "Search Document",
            "Search for specific words or phrases across all PDF pages."
        )

        search_keyword = st.text_input(
            "Search keyword",
            placeholder="e.g. NAICS, Eligibility, Deadline..."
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

                st.markdown(
                    f'<span class="badge badge-success">'
                    f'{len(search_results)} matching contexts</span>',
                    unsafe_allow_html=True
                )

                st.write("")

                for index, result in enumerate(search_results, start=1):

                    with st.container(border=True):

                        st.markdown(
                            f"""
                            <div class="result-head">
                                <span class="match-label">
                                    Result {index:02d}
                                </span>
                                <span class="badge badge-page">
                                    Page {result['page']}
                                </span>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )

                        preview = create_context_preview(
                            result["text"],
                            search_keyword.strip()
                        )

                        render_result_text(
                            highlight_keyword(
                                preview,
                                search_keyword.strip()
                            )
                        )

                        if st.button(
                            "Open matching page →",
                            key=f"search_jump_{index}",
                            use_container_width=True
                        ):

                            go_to_page(result["page"])

            else:

                st.warning(
                    "No matching results found. Try another keyword."
                )

        else:

            st.info(
                "Enter a keyword to search through the document.",
                icon="🔎"
            )


    # --------------------------------------------------
    # DOCUMENT VIEWER SECTION
    # --------------------------------------------------

    elif section == "📄 Document":

        section_header(
            "📄",
            "Document Viewer",
            "Browse the extracted text of your uploaded PDF."
        )

        target_page = st.session_state.get("target_page")

        if target_page:

            st.markdown(
                f'<span class="badge badge-page">'
                f'📍 Navigated to page {target_page}</span>',
                unsafe_allow_html=True
            )

            st.write("")

        for page in extracted_pages:

            with st.expander(
                f"📄 Page {page['page']}",
                expanded=(page["page"] == target_page)
            ):

                st.text(page["text"])


    # --------------------------------------------------
    # DOCUMENT MANAGER SECTION
    # --------------------------------------------------

    elif section == "🗂️ Documents":

        section_header(
            "🗂️",
            "Document Manager",
            "View and manage your previously uploaded documents."
        )

        documents = list_documents()

        if documents:

            st.markdown("### Saved Documents")

            st.caption(
                f"{len(documents)} documents registered in ContractIQ"
            )

            for document in documents:

                with st.container(border=True):

                    col1, col2 = st.columns([3, 1])

                    with col1:

                        st.markdown(
                            f"**📄 {html.escape(document['document_name'])}**"
                        )

                        st.caption(
                            f"Document ID: {document['id']}"
                        )

                    with col2:

                        st.metric(
                            "File Size",
                            f"{document['file_size_mb']:.2f} MB"
                        )

                    metric1, metric2, metric3 = st.columns(3)

                    metric1.metric(
                        "Pages",
                        document["total_pages"]
                    )

                    metric2.metric(
                        "Words",
                        f"{document['word_count']:,}"
                    )

                    metric3.metric(
                        "Characters",
                        f"{document['character_count']:,}"
                    )

                    with st.expander("View document details"):

                        document_details = get_document(
                            document["id"]
                        )

                        if document_details:

                            st.write(
                                "**Filename:**",
                                document_details["document_name"]
                            )

                            st.write(
                                "**Content Hash:**",
                                document_details["content_hash"]
                            )

                            st.write(
                                "**Created At:**",
                                document_details["created_at"]
                            )

                            st.write(
                                "**Last Updated:**",
                                document_details["updated_at"]
                            )

        else:

            st.info("No documents have been saved yet.")


else:

    # --------------------------------------------------
    # EMPTY STATE
    # --------------------------------------------------

    st.write("")

    st.markdown(
        '<div class="welcome-title">Welcome to ContractIQ</div>'
        '<div class="welcome-text">'
        'Upload a contract, RFP, RFQ or tender document '
        'to start extracting useful information.'
        '</div>',
        unsafe_allow_html=True
    )

    features = [
        (
            "🎯",
            "Extract",
            "Find important contract information using "
            "predefined pointers."
        ),
        (
            "🔎",
            "Search",
            "Search keywords and phrases throughout your PDF."
        ),
        (
            "📄",
            "Navigate",
            "View document pages and jump directly to "
            "matching content."
        ),
    ]

    columns = st.columns(3)

    for column, (icon, title, text) in zip(columns, features):

        with column:

            with st.container(border=True):

                st.markdown(
                    f"""
                    <div class="feature-icon">{icon}</div>
                    <div class="feature-title">{title}</div>
                    <div class="feature-text">{text}</div>
                    """,
                    unsafe_allow_html=True
                )

# ContractIQ

**A PDF-based contract and tender analysis workspace built with Python.**

ContractIQ is a document analysis application designed to help users extract, organize, and review important information from government tenders, RFPs, RFQs, Statements of Work (SOWs), and other contract-related PDF documents.

The goal is to simplify document review by allowing users to select specific information they want to find and view the extracted results in a structured format.

## Project Status

**Currently under development — V1**

The initial version focuses on PDF uploading, text extraction, and page-wise document viewing. Structured information extraction and persistent data storage are planned next.

## Features

### Implemented
- Upload PDF documents through a Streamlit interface.
- Extract text from PDF files using PyMuPDF.
- Extract content page by page.
- Display extracted text in expandable sections.
- Preserve page numbers for easier document navigation.

### Planned
- Search for keywords across PDF documents.
- Predefined pointers for important contract information.
- Custom pointers that users can create and save.
- Structured extraction results with source page references.
- SQLite database integration for storing pointers and extraction history.
- Export structured results for further analysis.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Streamlit | User interface |
| PyMuPDF | PDF text extraction |
| SQLite | Planned persistent storage |
| Pandas | Planned data handling and export |

## Getting Started

Follow these steps to run ContractIQ locally.

### 1. Clone the repository

```bash
git clone https://github.com/Harshnaruto7/ContractIQ.git
cd ContractIQ
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

### 3. Activate the virtual environment

**macOS / Linux**

```bash
source .venv/bin/activate
```

**Windows**

```bash
.venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the application

```bash
streamlit run app.py
```

The application will open in your browser, usually at:

`http://localhost:8501`

## Project Structure

```text
ContractIQ/
│
├── database/
│
├── app.py
├── pdf_extractor.py
├── test_extractor.py
│
├── requirements.txt
├── README.md
├── .gitignore
│
└── .venv/
```

| File / Directory | Description |
|---|---|
| `app.py` | Main Streamlit application |
| `pdf_extractor.py` | PDF text extraction functionality |
| `test_extractor.py` | Tests the PDF extraction module |
| `database/` | Planned location for database-related files |
| `requirements.txt` | Python dependencies |
| `.gitignore` | Files excluded from Git tracking |

## Planned Extraction Workflow

1. Upload a PDF document.
2. Extract its text page by page.
3. Select predefined or custom information pointers.
4. Process the document against the selected pointers.
5. Display structured extraction results with page references.
6. Store relevant extraction history and pointer definitions in SQLite.

## Development Philosophy

ContractIQ is being developed incrementally, starting with a simple and reliable PDF processing foundation.

The initial implementation uses text extraction and keyword-based processing. More advanced capabilities, such as OCR for scanned documents and semantic analysis, may be introduced in future versions.

The application aims to make contract and tender document review more organized, transparent, and efficient.

---

**Built with Python | Currently under active development**
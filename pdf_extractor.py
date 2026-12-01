
import pymupdf


def extract_text_from_pdf(pdf_file):
    """
    Extract text from a PDF file page by page.
    """

    extracted_pages = []

    pdf_document = pymupdf.open(stream=pdf_file.read(), filetype="pdf")

    for page_number, page in enumerate(pdf_document, start=1):

        page_text = page.get_text()

        extracted_pages.append({
            "page": page_number,
            "text": page_text
        })

    pdf_document.close()

    return extracted_pages

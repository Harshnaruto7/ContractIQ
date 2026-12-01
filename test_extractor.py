
from pdf_extractor import extract_text_from_pdf

with open("test.pdf", "rb") as pdf_file:

    extracted_pages = extract_text_from_pdf(pdf_file)

    for page in extracted_pages:
        print(f"\nPage {page['page']}")
        print(page["text"])

import os
import pdfplumber


def extract_text(pdf_path):

    if not pdf_path:
        raise ValueError("PDF file path is required.")

    if not os.path.exists(pdf_path):
        raise FileNotFoundError(
            f"PDF file not found: {pdf_path}"
        )

    if not os.path.isfile(pdf_path):
        raise ValueError("Provided path is not a file.")

    if os.path.getsize(pdf_path) == 0:
        raise ValueError("PDF file is empty.")

    extracted_pages = []

    try:
        with pdfplumber.open(pdf_path) as pdf:

            if not pdf.pages:
                raise ValueError("PDF contains no pages.")

            for page in pdf.pages:

                page_text = page.extract_text()

                if page_text and page_text.strip():
                    extracted_pages.append(page_text.strip())

    except (ValueError, FileNotFoundError):
        raise

    except Exception as error:
        raise RuntimeError(
            f"Unable to process PDF: {error}"
        ) from error

    return "\n".join(extracted_pages)

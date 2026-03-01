"""
PDF Ingestion Service
Extracts clean text from uploaded SAR PDFs using PyMuPDF.
Install: pip install pymupdf
"""

from typing import Union
from pathlib import Path


def extract_text_from_pdf(source: Union[str, bytes, Path]) -> str:
    """
    Extract clean text from a PDF.
    source: raw bytes (from FastAPI UploadFile) or a file path.
    """
    try:
        import fitz  # PyMuPDF
    except ImportError:
        raise ImportError("Run: pip install pymupdf")

    if isinstance(source, (str, Path)):
        doc = fitz.open(str(source))
    else:
        doc = fitz.open(stream=source, filetype="pdf")

    if doc.page_count == 0:
        raise ValueError("PDF is empty.")

    pages = []
    for i in range(doc.page_count):
        page = doc[i]
        text = page.get_text("text")
        if not text.strip():
            # Fallback for image-based pages
            blocks = page.get_text("blocks")
            text = "\n".join(b[4] for b in blocks if isinstance(b[4], str))
        pages.append(text.strip())

    doc.close()

    raw = "\n\n--- PAGE BREAK ---\n\n".join(p for p in pages if p)
    return _clean_text(raw)


def _clean_text(text: str) -> str:
    import re
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r' \n', '\n', text)
    return text.strip()
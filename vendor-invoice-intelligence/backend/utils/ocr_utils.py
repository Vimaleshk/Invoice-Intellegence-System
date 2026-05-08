"""
OCR utilities using EasyOCR / Tesseract for scanned invoices.
Falls back to regex-based parsing when OCR libraries are unavailable.
"""
import re
import os


def extract_text_from_image(filepath: str) -> str:
    """
    Try EasyOCR, fall back to Tesseract, then to placeholder.
    """
    try:
        import easyocr
        reader = easyocr.Reader(["en"], gpu=False, verbose=False)
        results = reader.readtext(filepath, detail=0)
        return "\n".join(results)
    except ImportError:
        pass

    try:
        import pytesseract
        from PIL import Image
        img = Image.open(filepath)
        return pytesseract.image_to_string(img)
    except ImportError:
        pass

    return f"[OCR unavailable – install easyocr or pytesseract to process: {os.path.basename(filepath)}]"


def parse_invoice_fields(text: str) -> dict:
    """
    Regex-based field extraction from OCR text.
    """
    fields = {
        "invoice_id": None,
        "vendor": None,
        "issue_date": None,
        "due_date": None,
        "total_amount": None,
    }

    # Invoice ID
    m = re.search(r"(?:Invoice|INV)[^\w]*([\w\-]+)", text, re.IGNORECASE)
    if m:
        fields["invoice_id"] = m.group(1).strip()

    # Amount patterns
    amounts = re.findall(r"\$\s*([\d,]+\.?\d*)", text)
    if amounts:
        fields["total_amount"] = float(amounts[-1].replace(",", ""))

    # Date patterns
    dates = re.findall(
        r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2})\b", text
    )
    if dates:
        fields["issue_date"] = dates[0]
        if len(dates) > 1:
            fields["due_date"] = dates[1]

    # Vendor (first capitalized line heuristic)
    for line in text.split("\n"):
        line = line.strip()
        if len(line) > 3 and line[0].isupper() and "Invoice" not in line:
            fields["vendor"] = line
            break

    return fields


def extract_from_pdf(filepath: str) -> str:
    """Extract text from PDF using pdfplumber or PyMuPDF."""
    try:
        import pdfplumber
        with pdfplumber.open(filepath) as pdf:
            return "\n".join(
                page.extract_text() or "" for page in pdf.pages
            )
    except ImportError:
        pass

    try:
        import fitz  # PyMuPDF
        doc = fitz.open(filepath)
        return "\n".join(page.get_text() for page in doc)
    except ImportError:
        pass

    return "[PDF extraction unavailable – install pdfplumber or PyMuPDF]"

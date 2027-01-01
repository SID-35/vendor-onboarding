"""Read a PDF and work out what kind of document it is."""

import io
import re

from pypdf import PdfReader

# Words that tell us what a document is.
CLUES = {
    "gst": ["GST REGISTRATION", "GOODS AND SERVICES TAX", "FORM GST REG"],
    "pan": ["PERMANENT ACCOUNT NUMBER", "INCOME TAX DEPARTMENT"],
    "tax": ["TAX REGISTRATION CERTIFICATE", "VAT REGISTRATION", "EMPLOYER IDENTIFICATION NUMBER",
            "BUSINESS PROFILE", "AUSTRALIAN BUSINESS"],
    "bank": ["CANCELLED CHEQUE", "BANK CONFIRMATION LETTER", "ACCOUNT HOLDER"],
}


def read_document(file_name, file_bytes):
    """Return the text, the document type and the name printed on it."""
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        text = "\n".join(page.extract_text() or "" for page in reader.pages).upper()
    except Exception:
        text = ""                       # damaged file: a person will look at it

    doc_type = "unknown"
    for kind, clues in CLUES.items():
        if any(clue in text for clue in clues):
            doc_type = kind
            break

    name = re.search(r"(?:LEGAL NAME|ACCOUNT HOLDER|NAME)\s*:\s*(.+)", text)
    return {
        "file": file_name,
        "text": text.strip(),
        "text_no_spaces": re.sub(r"\s", "", text),
        "type": doc_type,
        "name": name.group(1).strip() if name else "",
    }

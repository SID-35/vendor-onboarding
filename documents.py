"""
Read a document and work out what kind it is.

A normal PDF has real text inside, so we just take it. A scan or a photo is only
a picture, so Mistral OCR (an AI that reads documents) turns it into text first.
The AI only copies what it sees. It never sees the form, and it decides nothing.
"""

import base64
import io
import re

import requests

from pypdf import PdfReader

# Words that tell us what a document is.
CLUES = {
    "gst": ["GST REGISTRATION", "GOODS AND SERVICES TAX", "FORM GST REG"],
    "pan": ["PERMANENT ACCOUNT NUMBER", "INCOME TAX DEPARTMENT"],
    "tax": ["TAX REGISTRATION CERTIFICATE", "VAT REGISTRATION", "EMPLOYER IDENTIFICATION NUMBER",
            "BUSINESS PROFILE", "AUSTRALIAN BUSINESS"],
    "bank": ["CANCELLED CHEQUE", "BANK CONFIRMATION LETTER", "ACCOUNT HOLDER"],
}


PICTURES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def read_pdf_text(file_bytes):
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except Exception:
        return ""                       # damaged file


def read_with_ai(file_bytes, picture_type, key):
    """Ask Mistral OCR for the text. Any problem gives "", so a person will look at it."""
    data = base64.b64encode(file_bytes).decode()
    if picture_type:
        document = {"type": "image_url", "image_url": f"data:{picture_type};base64,{data}"}
    else:
        document = {"type": "document_url",
                    "document_url": f"data:application/pdf;base64,{data}"}
    try:
        answer = requests.post(
            "https://api.mistral.ai/v1/ocr", timeout=40,
            headers={"Authorization": f"Bearer {key}"},
            json={"model": "mistral-ocr-latest", "document": document})
        answer.raise_for_status()
        text = "\n".join(page["markdown"] for page in answer.json()["pages"])
    except (requests.RequestException, KeyError, TypeError, ValueError) as error:
        reply = getattr(error, "response", None)        # the log says why, never the key
        print("Mistral could not read a file:", type(error).__name__,
              f"{reply.status_code} {reply.text[:200]}" if reply is not None else "", flush=True)
        return ""
    return re.sub(r"[*#|`$\\]", " ", text).strip()       # remove the formatting marks


def read_document(file_name, file_bytes, key=""):
    """Return the text, the document type and the name printed on it."""
    ending = "." + file_name.lower().rsplit(".", 1)[-1]
    picture_type = PICTURES.get(ending)
    text = "" if picture_type else read_pdf_text(file_bytes)

    read_by_ai = False
    if len(text) < 20 and key:          # almost no text: it is a scan or a photo
        text = read_with_ai(file_bytes, picture_type, key)
        read_by_ai = bool(text)
    text = text.upper()

    doc_type = "unknown"
    for kind, clues in CLUES.items():
        if any(clue in text for clue in clues):
            doc_type = kind
            break

    name = re.search(r"(?:LEGAL NAME|ACCOUNT HOLDER|NAME)\s*:\s*(.+)", text)
    return {
        "file": file_name,
        "text": text,
        "text_no_spaces": re.sub(r"\s", "", text),
        "type": doc_type,
        "name": name.group(1).strip() if name else "",
        "read_by_ai": read_by_ai,
    }

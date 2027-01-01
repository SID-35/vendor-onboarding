"""Create the sample PDFs. Run once: python make_samples.py (needs fpdf2)."""

from fpdf import FPDF

import demo_data as demo


def make_pdf(file_name, title, lines):
    pdf = FPDF(format="A5", orientation="L")
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(170, 60, 40)
    pdf.cell(0, 8, "SAMPLE - FICTIONAL TEST DATA - NOT A REAL DOCUMENT",
             new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "B", 17)
    pdf.cell(0, 14, title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=12)
    for label, value in lines:
        pdf.cell(0, 9, f"{label}: {value}", new_x="LMARGIN", new_y="NEXT")
    pdf.output(demo.DOCS_FOLDER / file_name)


def make_set(prefix, vendor, bank=True):
    make_pdf(f"{prefix}_gst.pdf", "GST Registration Certificate",
             [("Legal name", vendor["legal_name"]), ("GSTIN", vendor["gstin"]),
              ("State", vendor["state"])])
    make_pdf(f"{prefix}_pan.pdf", "Permanent Account Number",
             [("Name", vendor["legal_name"]), ("PAN", vendor["pan"])])
    if bank:
        make_bank(f"{prefix}_bank.pdf", vendor)


def make_bank(file_name, vendor):
    make_pdf(file_name, "Cancelled Cheque",
             [("Bank", vendor["bank_name"]), ("Account holder", vendor["account_holder"]),
              ("Account number", vendor["account_number"]), ("IFSC", vendor["ifsc"])])


def make_abroad_set(prefix, vendor):
    make_pdf(f"{prefix}_tax.pdf", "Tax Registration Certificate",
             [("Legal name", vendor["legal_name"]), ("Tax ID", vendor["tax_id"]),
              ("Country", vendor["country"])])
    make_pdf(f"{prefix}_bank.pdf", "Bank Confirmation Letter",
             [("Bank", vendor["bank_name"]), ("Account holder", vendor["account_holder"]),
              ("IBAN", vendor["account_number"]), ("SWIFT", vendor["swift"])])


if __name__ == "__main__":
    demo.DOCS_FOLDER.mkdir(exist_ok=True)
    make_set("harbour", demo.HARBOUR)
    make_set("saffron", demo.SAFFRON)
    make_set("coral", demo.CORAL, bank=False)
    make_set("mango", demo.MANGO)
    make_set("juniper", demo.JUNIPER, bank=False)
    make_set("redwood", demo.REDWOOD)
    make_set("silver", demo.SILVER)
    make_bank("coral_new_bank.pdf", demo.CORAL_CHANGED)
    make_abroad_set("fernhollow", demo.FERNHOLLOW)
    make_abroad_set("lantern", demo.LANTERN)
    print("Sample PDFs created.")

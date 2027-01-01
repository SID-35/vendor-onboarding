"""
Fictional vendors for the demo. No real company, person or account is used.

SEED_VENDORS are run through the real process when a workspace is first opened,
so the dashboard has some history and the history checks have something to find.
"""

from pathlib import Path

from documents import read_document

DOCS_FOLDER = Path(__file__).parent / "sample_docs"


def vendor(legal_name, company_type, state, contact, email, phone, pan, gstin,
           bank, account_holder, account_number, ifsc):
    return {
        "country": "India",
        "legal_name": legal_name, "company_type": company_type, "state": state,
        "contact_name": contact, "email": email, "phone": phone,
        "pan": pan, "gstin": gstin, "bank_name": bank,
        "account_holder": account_holder, "account_number": account_number,
        "ifsc": ifsc,
    }


HARBOUR = vendor("Harbour Lane Logistics Private Limited", "Private Limited", "Maharashtra",
                 "Ritu Menon", "accounts@harbourlane.example", "9820011223",
                 "QZHCH4821K", "27QZHCH4821K1ZJ", "HDFC Bank",
                 "Harbour Lane Logistics Private Limited", "50100482913377", "HDFC0000123")
SAFFRON = vendor("Saffron Peak Foods LLP", "LLP", "Karnataka",
                 "Imran Qureshi", "finance@saffronpeak.example", "9845098450",
                 "QZSFS7316M", "29QZSFS7316M1ZF", "ICICI Bank",
                 "Saffron Peak Foods LLP", "019305007214", "ICIC0000193")
CORAL = vendor("Coral Bay Packaging Private Limited", "Private Limited", "Tamil Nadu",
               "Anita Raj", "anita@coralbay.example", "9884012345",
               "QZCCC5590R", "33QZCCC5590R1ZA", "Axis Bank",
               "Coral Bay Packaging Private Limited", "918020047716325", "UTIB0000918")
MANGO = vendor("Blue Mango Textiles Private Limited", "Private Limited", "Gujarat",
               "Karan Shah", "karan@bluemango.example", "9825033445",
               "QZBCB2264P", "24QZBCB2264P1ZQ", "Kotak Mahindra Bank",
               "BLUE MANGO TEXTILES PVT LTD", "7411900263", "KKBK0000741")
JUNIPER = vendor("Juniper Office Supplies LLP", "LLP", "Delhi",
                 "Neha Gill", "neha@juniperoffice.example", "",
                 "QZJFJ9037D", "07QZJFJ9037D1ZG", "State Bank of India",
                 "Juniper Office Supplies LLP", "38114420965", "SBIN0000811")
REDWOOD = vendor("Redwood Facility Services Private Limited", "Private Limited", "Haryana",
                 "Vivek Nair", "vivek@redwoodfs.example", "9811076543",
                 "QZRCR6178F", "06QZTCM3405L1ZA", "Punjab National Bank",
                 "Redwood Facility Services Private Limited", "4402008700561", "PUNB0440200")
SILVER = vendor("Silverline Event Works Private Limited", "Private Limited", "Maharashtra",
                "Pooja Deshmukh", "pooja@silverline.example", "9819055667",
                "QZSCS8842T", "27QZSCS8842T1Z2", "HDFC Bank",
                "Silverline Event Works Private Limited", "50100482913377", "HDFC0000123")
CORAL_CHANGED = {**CORAL, "account_number": "20457710093", "ifsc": "SBIN0002045",
                 "bank_name": "State Bank of India", "phone": "9003344556"}

FINCH = vendor("Copper Finch Stationers LLP", "LLP", "Kerala",
               "Maya Joseph", "maya@copperfinch.example", "9847011223",
               "QZNFN4410H", "32QZNFN4410H1ZO", "Canara Bank",
               "Copper Finch Stationers LLP", "0725101043388", "CNRB0000725")


def vendor_abroad(country, legal_name, contact, email, phone, tax_id,
                  bank, account_number, swift):
    return {
        "country": country, "legal_name": legal_name, "contact_name": contact,
        "email": email, "phone": phone, "tax_id": tax_id, "bank_name": bank,
        "account_holder": legal_name, "account_number": account_number, "swift": swift,
    }


FERNHOLLOW = vendor_abroad("United Kingdom", "Fernhollow Print Studio Limited",
                           "Alice Brook", "alice@fernhollow.example", "+447700900123",
                           "GB999000123", "Northbridge Bank",
                           "GB78ZZZZ00112200334455", "ZZZZGB2L")
LANTERN = vendor_abroad("United Arab Emirates", "Desert Lantern Trading LLC",
                        "Omar Haddad", "omar@desertlantern.example", "+971500000123",
                        "GB999000456", "Palm Coast Bank",
                        "AE120990000123456789012", "ZZZZAEAD")

SEED_VENDORS = [
    (HARBOUR, {"gst": "harbour_gst.pdf", "pan": "harbour_pan.pdf", "bank": "harbour_bank.pdf"}),
    (SAFFRON, {"gst": "saffron_gst.pdf", "pan": "saffron_pan.pdf", "bank": "saffron_bank.pdf"}),
    (CORAL, {"gst": "coral_gst.pdf", "pan": "coral_pan.pdf"}),      # cheque missing
]

SCENARIOS = {
    "Happy path": {
        "short": "Everything is correct",
        "about": "Blue Mango Textiles. Everything is correct. The bank writes the name as "
                 "PVT LTD, and the process understands it is the same company.",
        "expect": "Approved",
        "vendor": MANGO,
        "docs": {"gst": "mango_gst.pdf", "pan": "mango_pan.pdf", "bank": "mango_bank.pdf"},
    },
    "1. Wrong document": {
        "short": "GST certificate sent as the cheque",
        "about": "Juniper Office Supplies. The GST certificate was attached again in place of "
                 "the cheque, and the phone number is blank.",
        "expect": "Pending, waiting on the vendor",
        "vendor": JUNIPER,
        "docs": {"gst": "juniper_gst.pdf", "pan": "juniper_pan.pdf", "bank": "juniper_gst.pdf"},
    },
    "2. Mismatched IDs": {
        "short": "Two tax IDs, two businesses",
        "about": "Redwood Facility Services. The PAN and GSTIN are both valid, but the PAN "
                 "hidden inside the GSTIN is another company's.",
        "expect": "Rejected",
        "vendor": REDWOOD,
        "docs": {"gst": "redwood_gst.pdf", "pan": "redwood_pan.pdf", "bank": "redwood_bank.pdf"},
    },
    "3. Shared account": {
        "short": "Bank account used by someone else",
        "about": "Silverline Event Works. The submission is perfect by itself, but its bank "
                 "account already belongs to an approved vendor.",
        "expect": "Rejected",
        "vendor": SILVER,
        "docs": {"gst": "silver_gst.pdf", "pan": "silver_pan.pdf", "bank": "silver_bank.pdf"},
    },
    "4. Bank switch": {
        "short": "New bank account on the second try",
        "about": "Coral Bay Packaging was pending because of a missing cheque. It comes back "
                 "with the cheque, but for a new bank account and a new phone number.",
        "expect": "Pending, waiting on our team",
        "vendor": CORAL_CHANGED,
        "docs": {"gst": "coral_gst.pdf", "pan": "coral_pan.pdf", "bank": "coral_new_bank.pdf"},
    },
    "Scanned cheque": {
        "short": "A photo that AI has to read",
        "about": "Copper Finch Stationers sends a phone photo of its cheque. There is no text "
                 "inside a photo, so AI reads it first. The fixed rules still decide.",
        "expect": "Approved",
        "vendor": FINCH,
        "docs": {"gst": "finch_gst.pdf", "pan": "finch_pan.pdf", "bank": "finch_cheque.jpg"},
    },
    "UK vendor": {
        "short": "Correct, with UK details",
        "about": "Fernhollow Print Studio, from the United Kingdom. Everything is correct. The "
                 "form asks for a VAT number, IBAN and SWIFT code in place of Indian details.",
        "expect": "Approved",
        "vendor": FERNHOLLOW,
        "docs": {"tax": "fernhollow_tax.pdf", "bank": "fernhollow_bank.pdf"},
    },
    "Wrong country tax ID": {
        "short": "Says UAE, gives a British ID",
        "about": "Desert Lantern Trading says it is in the United Arab Emirates. The form and "
                 "certificate agree with each other, but the tax ID is a British one.",
        "expect": "Pending, waiting on the vendor",
        "vendor": LANTERN,
        "docs": {"tax": "lantern_tax.pdf", "bank": "lantern_bank.pdf"},
    },
}


def load_docs(file_names, key=""):
    """Read the sample files with the same reader used for real uploads."""
    return {kind: read_document(name, (DOCS_FOLDER / name).read_bytes(), key)
            for kind, name in file_names.items()}

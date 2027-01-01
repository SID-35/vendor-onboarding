"""What we know about each country outside India. India has its own rules in checks.py."""

import re

ANOTHER = "Another country"

# code: the two letters used in SWIFT codes and IBANs.
# pattern: how a tax ID looks, without spaces or dashes.
# iban: how long an IBAN is there. None means the country does not use IBANs.
COUNTRIES = {
    "United Kingdom": {"code": "GB", "tax_name": "VAT number", "example": "GB123456789",
                       "pattern": r"GB[0-9]{9}", "iban": 22},
    "United States": {"code": "US", "tax_name": "Employer ID number (EIN)", "example": "12-3456789",
                      "pattern": r"[0-9]{9}", "iban": None},
    "United Arab Emirates": {"code": "AE", "tax_name": "Tax registration number (TRN)",
                             "example": "100123456700003", "pattern": r"100[0-9]{12}", "iban": 23},
    "Singapore": {"code": "SG", "tax_name": "Entity number (UEN)", "example": "201912345K",
                  "pattern": r"[0-9]{8,9}[A-Z]|[TSR][0-9]{2}[A-Z]{2}[0-9]{4}[A-Z]", "iban": None},
    "Australia": {"code": "AU", "tax_name": "Business number (ABN)", "example": "12 345 678 901",
                  "pattern": r"[0-9]{11}", "iban": None},
    "Germany": {"code": "DE", "tax_name": "VAT number", "example": "DE123456789",
                "pattern": r"DE[0-9]{9}", "iban": 22},
}

ALL_COUNTRIES = ["India", *COUNTRIES, ANOTHER]


def tax_id_fits(country, tax_id):
    return bool(re.fullmatch(COUNTRIES[country]["pattern"], tax_id))


def whose_tax_id(tax_id):
    """Which country's pattern does this tax ID fit? None when it fits no country."""
    for country in COUNTRIES:
        if tax_id_fits(country, tax_id):
            return country
    return None


def valid_iban(iban, length):
    """An IBAN has two check digits, so a typing mistake can be caught."""
    if len(iban) != length or not re.fullmatch(r"[A-Z]{2}[0-9]{2}[A-Z0-9]+", iban):
        return False
    moved = iban[4:] + iban[:4]                       # move the first four to the end
    digits = "".join(str(int(letter, 36)) for letter in moved)     # A becomes 10, B 11...
    return int(digits) % 97 == 1

"""
The rules. Every check returns one "finding", which is a small dictionary:

    check   - short name of the check
    level   - what the result means (see below)
    reason  - what we found, written for OUR team
    ask     - what the VENDOR must do (empty when the vendor has nothing to do)
    action  - what OUR TEAM must do (empty when there is nothing to do)

There are four levels:

    ok      - the check passed
    vendor  - the vendor can fix this          -> Pending, waiting on the vendor
    team    - a person on our side must look   -> Pending, waiting on our team
    reject  - the details contradict each other -> Rejected
"""

import re
from difflib import SequenceMatcher

from countries import ANOTHER, COUNTRIES, tax_id_fits, valid_iban, whose_tax_id

# The first two digits of a GSTIN are a state code.
STATE_CODES = {
    "01": "Jammu and Kashmir", "02": "Himachal Pradesh", "03": "Punjab",
    "04": "Chandigarh", "05": "Uttarakhand", "06": "Haryana", "07": "Delhi",
    "08": "Rajasthan", "09": "Uttar Pradesh", "10": "Bihar", "11": "Sikkim",
    "12": "Arunachal Pradesh", "13": "Nagaland", "14": "Manipur",
    "15": "Mizoram", "16": "Tripura", "17": "Meghalaya", "18": "Assam",
    "19": "West Bengal", "20": "Jharkhand", "21": "Odisha",
    "22": "Chhattisgarh", "23": "Madhya Pradesh", "24": "Gujarat",
    "27": "Maharashtra", "29": "Karnataka", "30": "Goa", "32": "Kerala",
    "33": "Tamil Nadu", "34": "Puducherry", "36": "Telangana",
    "37": "Andhra Pradesh",
}

# The fourth letter of a PAN says what kind of holder it belongs to.
PAN_HOLDER_LETTER = {
    "Private Limited": "C",
    "Public Limited": "C",
    "LLP": "F",
    "Partnership": "F",
    "Proprietorship": "P",
}

# The first four letters of an IFSC are the bank.
BANK_CODES = {
    "HDFC Bank": "HDFC",
    "ICICI Bank": "ICIC",
    "State Bank of India": "SBIN",
    "Axis Bank": "UTIB",
    "Kotak Mahindra Bank": "KKBK",
    "Punjab National Bank": "PUNB",
    "Bank of Baroda": "BARB",
    "Canara Bank": "CNRB",
}

INDIA_FIELDS = {
    "legal_name": "Registered company name",
    "company_type": "Company type",
    "state": "State",
    "contact_name": "Contact person",
    "email": "Email address",
    "phone": "Phone number",
    "pan": "PAN",
    "gstin": "GSTIN",
    "bank_name": "Bank name",
    "account_holder": "Name on the bank account",
    "account_number": "Bank account number",
    "ifsc": "IFSC code",
}

ABROAD_FIELDS = {
    "legal_name": "Registered company name",
    "tax_id": "Tax ID",
    "contact_name": "Contact person",
    "email": "Email address",
    "phone": "Phone number",
    "bank_name": "Bank name",
    "account_holder": "Name on the bank account",
    "account_number": "IBAN or account number",
    "swift": "SWIFT code",
}

INDIA_DOCS = {
    "gst": "GST registration certificate",
    "pan": "PAN card",
    "bank": "Cancelled cheque or bank letter",
}

ABROAD_DOCS = {
    "tax": "Tax registration certificate",
    "bank": "Bank letter",
}


def fields_for(country):
    """Which details we need depends on the country."""
    if country == "India":
        return INDIA_FIELDS
    if country == ANOTHER:
        return {"country_name": "Country name", **ABROAD_FIELDS}
    return ABROAD_FIELDS


def docs_for(country):
    return INDIA_DOCS if country == "India" else ABROAD_DOCS


def finding(check, level, reason, ask="", action=""):
    return {"check": check, "level": level, "reason": reason,
            "ask": ask, "action": action}


# ---------- small helpers ----------

def clean_name(name):
    """'ABC Foods Pvt. Ltd.' and 'ABC FOODS PRIVATE LIMITED' become the same."""
    name = re.sub(r"[^A-Z0-9 ]", " ", name.upper().replace("&", " AND "))
    short_forms = {"PVT": "PRIVATE", "LTD": "LIMITED", "CO": "COMPANY"}
    return " ".join(short_forms.get(word, word) for word in name.split())


def names_match(first, second):
    """True when two names are the same, allowing for a small typing slip."""
    endings = {"PRIVATE", "LIMITED", "LLP"}
    first, second = clean_name(first).split(), clean_name(second).split()
    if endings & set(first) != endings & set(second):
        return False                    # an LLP is not a private limited company
    # Compare without the endings. They are long, and would hide a real difference.
    first = " ".join(word for word in first if word not in endings)
    second = " ".join(word for word in second if word not in endings)
    return SequenceMatcher(None, first, second).ratio() >= 0.92


def name_is_on(doc, name):
    """Is this name on the document, either after a label like 'Name:' or anywhere else?"""
    if doc["name"] and names_match(doc["name"], name):
        return True
    return not doc["name"] and clean_name(name) in clean_name(doc["text"])


def gstin_check_letter(first_14):
    """The last character of a GSTIN is worked out from the first 14."""
    letters = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    total = 0
    for position, letter in enumerate(first_14):
        weight = 1 if position % 2 == 0 else 2
        value = letters.index(letter) * weight
        total += value // 36 + value % 36
    return letters[(36 - total % 36) % 36]


def valid_pan(pan):
    return bool(re.fullmatch(r"[A-Z]{5}[0-9]{4}[A-Z]", pan))


def valid_gstin(gstin):
    pattern = r"[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][0-9A-Z]Z[0-9A-Z]"
    if not re.fullmatch(pattern, gstin):
        return False
    return gstin_check_letter(gstin[:14]) == gstin[14]


def last_four(number):
    return "ending " + number[-4:] if number else "(blank)"


# ---------- stage 1: is anything missing? ----------

def check_complete(vendor, docs):
    results = []
    fields, needed_docs = fields_for(vendor["country"]), docs_for(vendor["country"])
    for field, label in fields.items():
        if not vendor.get(field):
            results.append(finding(
                label, "vendor", "Left blank.",
                ask=f"Fill in this field: {label}."))
    for kind, label in needed_docs.items():
        if kind not in docs:
            results.append(finding(
                label, "vendor", "Not attached.",
                ask=f"Attach this document: {label}."))
    if not results:
        results.append(finding("All fields and documents", "ok",
                               f"{len(fields)} fields filled in and "
                               f"{len(needed_docs)} documents attached."))
    return results


# ---------- stage 2: is each detail valid on its own? ----------

def test(results, check, value, is_valid, good, bad, ask):
    """Add one pass or fail to the results."""
    if not value:
        return                          # a blank was already reported
    if is_valid:
        results.append(finding(check, "ok", good))
    else:
        results.append(finding(check, "vendor", bad, ask=ask))


def check_formats(vendor):
    results = []
    if vendor["country"] == "India":
        check_india_numbers(vendor, results)
    else:
        check_abroad_numbers(vendor, results)
    test(results, "Email address", vendor["email"],
         re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", vendor["email"]),
         "Looks like a real address.",
         f"{vendor['email']} is not a complete email address.",
         "Check your email address.")
    return results


def check_india_numbers(vendor, results):
    pan, gstin = vendor["pan"], vendor["gstin"]
    test(results, "PAN format", pan, valid_pan(pan),
         f"{pan} has the right pattern.",
         f"{pan} is not a valid PAN pattern.",
         "Check your PAN. It should look like ABCDE1234F.")
    test(results, "GSTIN format", gstin, valid_gstin(gstin),
         f"{gstin} has the right pattern and its check character is correct.",
         f"{gstin} fails the GSTIN pattern or check character.",
         "Check your 15-character GSTIN for a typing mistake.")
    test(results, "IFSC format", vendor["ifsc"],
         re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", vendor["ifsc"]),
         f"{vendor['ifsc']} has the right pattern.",
         f"{vendor['ifsc']} is not a valid IFSC pattern.",
         "Check your IFSC code. It is printed on your cheque.")
    test(results, "Account number", vendor["account_number"],
         re.fullmatch(r"[0-9]{9,18}", vendor["account_number"]),
         "Has between 9 and 18 digits.",
         "Is not 9 to 18 digits.",
         "Check your bank account number. It should be 9 to 18 digits.")
    test(results, "Phone number", vendor["phone"],
         re.fullmatch(r"[6-9][0-9]{9}", vendor["phone"]),
         "Is a 10-digit Indian mobile number.",
         f"{vendor['phone']} is not a 10-digit mobile number.",
         "Check your 10-digit mobile number.")


def check_abroad_numbers(vendor, results):
    country, tax_id, account = vendor["country"], vendor["tax_id"], vendor["account_number"]

    if country == ANOTHER:
        if tax_id:
            results.append(finding(
                "Tax ID fits the country", "team",
                f"We have no tax ID rule for {vendor['country_name'] or 'this country'}.",
                action="Look up how tax IDs work there, and check this one by hand."))
    else:
        rule = COUNTRIES[country]
        other = whose_tax_id(tax_id)
        looks_like = f" It matches the {other} format." if other else ""
        test(results, "Tax ID fits the country", tax_id, tax_id_fits(country, tax_id),
             f"{tax_id} matches the {country} format.",
             f"{tax_id} does not match the {country} format.{looks_like}",
             f"The tax ID you gave does not match the {country} format. Send your {rule['tax_name']}, "
             f"which looks like {rule['example']}, or correct the country.")

    iban_length = COUNTRIES[country]["iban"] if country != ANOTHER else None
    if iban_length:
        test(results, "IBAN", account, valid_iban(account, iban_length),
             "Has the right length and its check digits are correct.",
             f"Is not a valid {iban_length}-character IBAN.",
             "Check your IBAN for a typing mistake. It is printed on your bank statement.")
    else:
        test(results, "Account number", account, re.fullmatch(r"[A-Z0-9]{4,34}", account),
             "Has a normal length.",
             "Does not look like a bank account number.",
             "Check your bank account number.")
    test(results, "SWIFT code", vendor["swift"],
         re.fullmatch(r"[A-Z]{6}[A-Z0-9]{2}([A-Z0-9]{3})?", vendor["swift"]),
         f"{vendor['swift']} has the right pattern.",
         f"{vendor['swift']} is not 8 or 11 characters in the SWIFT pattern.",
         "Check your SWIFT code. Your bank can confirm it.")
    test(results, "Phone number", vendor["phone"],
         re.fullmatch(r"\+[0-9]{8,15}", vendor["phone"]),
         "Has a country code.",
         f"{vendor['phone']} does not start with + and a country code.",
         "Give your phone number with its country code, such as +44.")


# ---------- stage 3: do the documents back up the form? ----------

def check_documents(vendor, docs):
    results = []
    for kind, label in docs_for(vendor["country"]).items():
        if kind not in docs:
            continue                    # already reported as missing
        doc = docs[kind]

        if not doc["text"]:
            results.append(finding(
                label, "team", f"We could not read {doc['file']}. It may be a scan.",
                action=f"Open {doc['file']} and compare it with the form by eye."))
            continue

        if doc["type"] == "unknown" and doc["read_by_ai"]:
            results.append(finding(
                label, "team", f"AI read {doc['file']}, but we can't tell what document it is.",
                action=f"Open {doc['file']} and compare it with the form by eye."))
            continue

        if doc["type"] != kind:
            found = {**ABROAD_DOCS, **INDIA_DOCS}.get(doc["type"], "document we do not recognise")
            results.append(finding(
                label, "vendor", f"Wrong document: {doc['file']} is a {found}.",
                ask=f"We asked for: {label}. The file you attached is a {found}. "
                    "Please attach the right one."))
            continue

        # Which details should this document prove?
        wanted = {
            "gst": [("GSTIN", "gstin")],
            "pan": [("PAN", "pan")],
            "tax": [("tax ID", "tax_id")],
            "bank": [("account number", "account_number"), ("IFSC", "ifsc"), ("SWIFT code", "swift")],
        }[kind]
        numbers_on_doc = doc["text_no_spaces"].replace("-", "")
        problems = [name for name, field in wanted
                    if vendor.get(field) and vendor[field] not in numbers_on_doc]

        name_on_form = vendor["account_holder"] if kind == "bank" else vendor["legal_name"]
        if name_on_form and not name_is_on(doc, name_on_form):
            problems.append("name")

        if problems and doc["read_by_ai"]:
            # The AI may have misread it, so we don't blame the vendor yet.
            what = " and ".join(problems)
            results.append(finding(
                label, "team", f"AI read {doc['file']}, and the {what} does not match the form.",
                action=f"Open {doc['file']} and check the {what} by eye. The AI may have "
                       "misread it. If it really is different, ask the vendor."))
        elif problems:
            what = " and ".join(problems)
            results.append(finding(
                label, "vendor", f"The {what} on {doc['file']} does not match the form.",
                ask=f"The {what} on your {label} is different from the form. "
                    "Correct the form or attach the right document."))
        else:
            how = " (a scan, read by AI)" if doc["read_by_ai"] else ""
            results.append(finding(label, "ok", f"{doc['file']}{how} matches the form."))
    return results


# ---------- stage 4: do the details agree with each other? ----------

def check_consistency(vendor):
    results = []
    if vendor["country"] == "India":
        check_india_details(vendor, results)
    elif vendor["country"] != ANOTHER:
        check_bank_country(vendor, results)

    if vendor["legal_name"] and vendor["account_holder"]:
        if names_match(vendor["legal_name"], vendor["account_holder"]):
            results.append(finding("Bank account name", "ok",
                                   "The account is in the company's name."))
        else:
            results.append(finding(
                "Bank account name", "vendor",
                f"The account belongs to {vendor['account_holder']}, "
                f"not {vendor['legal_name']}.",
                ask="We can only pay an account in your company's registered name. "
                    "Please give us that account."))
    return results


def check_bank_country(vendor, results):
    """Letters 5 and 6 of a SWIFT code are the bank's country. An IBAN starts with it."""
    code = COUNTRIES[vendor["country"]]["code"]
    found = set()
    if re.match(r"[A-Z]{6}", vendor["swift"]):
        found.add(vendor["swift"][4:6])
    if re.match(r"[A-Z]{2}[0-9]{2}", vendor["account_number"]):
        found.add(vendor["account_number"][:2])
    if not found:
        return
    if found == {code}:
        results.append(finding("Bank country", "ok", f"The bank is in {vendor['country']} too."))
    else:
        elsewhere = " and ".join(sorted(found - {code}))
        results.append(finding(
            "Bank country", "team",
            f"The vendor is in {vendor['country']}, but the bank details are from "
            f"country code {elsewhere}.",
            action="Do not pay yet. Find the company's phone number independently, call, "
                   "and ask why the bank is in another country."))


def check_india_details(vendor, results):
    pan, gstin = vendor["pan"], vendor["gstin"]

    if valid_pan(pan) and valid_gstin(gstin):
        pan_inside = gstin[2:12]        # characters 3 to 12 of a GSTIN are a PAN
        different = sum(a != b for a, b in zip(pan, pan_inside))
        if different == 0:
            results.append(finding("PAN inside the GSTIN", "ok",
                                   f"The PAN inside the GSTIN is also {pan}."))
        elif different <= 2:
            results.append(finding(
                "PAN inside the GSTIN", "vendor",
                f"The GSTIN contains {pan_inside} but the form says {pan}. "
                "Only 1 or 2 characters differ, so this looks like a typing mistake.",
                ask="Your PAN and GSTIN do not match. Please check both for a typing mistake."))
        else:
            results.append(finding(
                "PAN inside the GSTIN", "reject",
                f"The GSTIN contains {pan_inside}, a different PAN from {pan}. "
                "Each number is well formed alone, but they point to two different businesses.",
                action="Do not tell the vendor which check failed. "
                       "Refer the case to the compliance lead."))

    if valid_gstin(gstin) and vendor["state"]:
        gst_state = STATE_CODES.get(gstin[:2], "an unknown state")
        if gst_state == vendor["state"]:
            results.append(finding("GSTIN state", "ok",
                                   f"Code {gstin[:2]} is {gst_state}, same as the address."))
        else:
            results.append(finding(
                "GSTIN state", "vendor",
                f"The GSTIN is registered in {gst_state} but the address is in {vendor['state']}.",
                ask=f"Your GSTIN is registered in {gst_state} but your address is in "
                    f"{vendor['state']}. Send the GSTIN for {vendor['state']} or correct the address."))

    if valid_pan(pan) and vendor["company_type"]:
        if pan[3] == PAN_HOLDER_LETTER[vendor["company_type"]]:
            results.append(finding("PAN holder type", "ok",
                                   f"The letter {pan[3]} fits a {vendor['company_type']} business."))
        else:
            results.append(finding(
                "PAN holder type", "vendor",
                f"The fourth letter of the PAN is {pan[3]}, which does not fit "
                f"{vendor['company_type']}.",
                ask="Your PAN does not match the company type you chose. "
                    "Please use the company's own PAN or correct the company type."))

    if vendor["ifsc"] and vendor["bank_name"]:
        if vendor["ifsc"][:4] == BANK_CODES[vendor["bank_name"]]:
            results.append(finding("IFSC and bank", "ok",
                                   f"{vendor['ifsc'][:4]} is {vendor['bank_name']}."))
        else:
            results.append(finding(
                "IFSC and bank", "vendor",
                f"{vendor['ifsc'][:4]} is not the code for {vendor['bank_name']}.",
                ask="Your IFSC code does not belong to the bank you chose. Please check both."))


# ---------- stage 5: have we seen any of this before? ----------

def find_previous(vendor, history):
    """The latest run for the same business, or None. history is newest first."""
    for run in history:
        for field in ["pan", "gstin", "tax_id"]:
            if vendor.get(field) and vendor[field] == run["vendor"].get(field):
                return run
    return None


def check_history(vendor, history):
    results = []
    previous = find_previous(vendor, history)
    account = vendor["account_number"]

    # Is another business already using this bank account?
    own_case = previous["case_id"] if previous else None
    others = [run for run in history
              if account and run["vendor"]["account_number"] == account
              and run["case_id"] != own_case]
    if others:
        # An approved vendor using the account is the strongest evidence.
        others.sort(key=lambda run: run["status"] != "Approved")
        other = others[0]
        approved = other["status"] == "Approved"
        results.append(finding(
            "Shared bank account", "reject" if approved else "team",
            f"Account {last_four(account)} is already used by {other['vendor']['legal_name']} "
            f"({other['case_id']}, {other['status'].lower()}), which has a different tax ID.",
            action="Do not tell the vendor which check failed. Review both vendors together, "
                   f"and check recent payments to {other['case_id']}."))
    elif account:
        results.append(finding("Shared bank account", "ok",
                               "No other vendor uses this account."))

    if previous is None:
        results.append(finding("Earlier attempts", "ok", "First time we have seen this business."))
        return results

    # Did the last attempt leave a question that only our team can close? Sending the
    # form again must not make it disappear.
    still_open = [item for item in previous["findings"]
                  if item["level"] == "team" and item["stage"] == "History"
                  and item["check"] != "Shared bank account"]       # checked again above
    if previous["status"] == "Pending" and still_open:
        for item in still_open:
            results.append(finding(item["check"], "team", item["reason"],
                                   action=item["action"]))
        return results

    old_account = previous["vendor"]["account_number"]
    if old_account and account and old_account != account:
        phone = previous["vendor"]["phone"]
        call = (f"Call {phone}, the number from the EARLIER submission, not any new number"
                if phone else "Find the company's phone number independently")
        results.append(finding(
            "Change of bank details", "team",
            f"The bank account changed from {last_four(old_account)} to {last_four(account)} "
            f"since attempt {previous['attempt']}.",
            action=f"{call}, and confirm the change before approving."))
    elif previous["status"] == "Approved":
        results.append(finding(
            "Duplicate application", "team",
            f"This business was already approved as {previous['case_id']}.",
            action="Close this as a duplicate, or confirm why it was sent again."))
    elif previous["status"] == "Rejected":
        results.append(finding(
            "Earlier rejection", "team",
            f"{previous['case_id']} was rejected on an earlier attempt.",
            action="Read the earlier rejection before approving."))
    else:
        results.append(finding(
            "Change of bank details", "ok",
            f"Same bank account as attempt {previous['attempt']}."))
    return results


# ---------- stage 6: decide ----------

def decide(findings):
    """Turn all the findings into (status, waiting_on)."""
    levels = {item["level"] for item in findings}
    if "reject" in levels:
        return "Rejected", "Nobody"
    if "team" in levels:
        return "Pending", "Our team"
    if "vendor" in levels:
        return "Pending", "Vendor"
    return "Approved", "Nobody"


def run_stages(vendor, docs, history):
    """Run every stage in order, handing back each result as it finishes.

    We do not stop at the first problem. The vendor should get ONE message
    listing everything to fix, not five messages one after another.
    """
    yield "Completeness", "Is anything missing?", check_complete(vendor, docs)
    yield "Validity", "Is each detail valid on its own?", check_formats(vendor)
    yield "Documents", "Do the documents back up the form?", check_documents(vendor, docs)
    yield "Consistency", "Do the details agree with each other?", check_consistency(vendor)
    yield "History", "Have we seen any of this before?", check_history(vendor, history)

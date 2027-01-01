# Vendor Check Desk

Checks a new vendor's details and documents, then marks it approved, pending or rejected, and explains why.

Built for the Zamp AI Solutions Analyst case study, PS-2 (vendor onboarding). All vendors, people and documents are fictional.

## The process

```mermaid
flowchart TD
    A[Vendor sends form and 3 PDFs] --> B[1. Completeness: is anything missing?]
    B --> C[2. Validity: is each detail valid on its own?]
    C --> D[3. Documents: do they back up the form?]
    D --> E[4. Consistency: do the details agree with each other?]
    E --> F[5. History: have we seen any of this before?]
    F --> G{6. Decision}
    G -->|All passed| H[Approved]
    G -->|Vendor can fix it| I[Pending, waiting on vendor]
    G -->|A person should look| J[Pending, waiting on our team]
    G -->|Details contradict each other| K[Rejected]
    I -->|Vendor sends it again| A
    J -->|Reviewer decides| H
    J -->|Reviewer decides| K
```

## Edge cases

| Case | What happens | Result |
|---|---|---|
| Wrong document | The GST certificate is attached in place of the cheque, and the phone number is blank | Pending. One message asks for both |
| Mismatched IDs | The PAN and GSTIN are each well formed, but the GSTIN contains another company's PAN | Rejected |
| Shared account | The bank account already belongs to an approved vendor | Rejected |
| Bank switch | A pending vendor comes back with a new bank account and phone number | Pending. A person calls the original number |

## Vendors from other countries

The form changes with the country. India asks for PAN, GSTIN and IFSC. Other countries ask for a tax ID, an IBAN or account number, and a SWIFT code. Two demos show this: a UK vendor that passes, and a vendor in the UAE that gives a British tax ID.

## Scans and photos

Normal PDFs have text inside, so the app reads it directly. Scans and photos are only pictures, so an AI model run by Groq turns them into text. The AI never sees the form and never decides. If something the AI read does not match the form, a person looks, because the AI may have misread it.

To turn it on, put `GROQ_API_KEY = "your key"` in `.streamlit/secrets.toml`, or in the app's Secrets on Streamlit Cloud. Never add the key to GitHub.

## A person's three choices

When a case is waiting on our team, a reviewer can approve it, reject it or ask the vendor for something else. What they write is saved with the case. If the vendor sends the form again while our team still has an open question about its history, the new attempt waits too.

## Run it

```
pip install -r requirements.txt
streamlit run app.py
```

Tests: `pip install pytest`, then `python -m pytest`

## Files

| File | Job |
|---|---|
| `app.py` | The screens |
| `look.py` | Colours, cards and banners |
| `process.py` | Joins the steps together |
| `checks.py` | Every rule, and the decision |
| `countries.py` | Tax ID patterns and IBAN rules for other countries |
| `documents.py` | Reads the PDFs, and sends scans to an AI run by Groq |
| `messages.py` | Writes the vendor message and the private note |
| `database.py` | Saves every run |
| `demo_data.py`, `make_samples.py`, `sample_docs/` | Fictional demo vendors and documents |

## Limits

- It checks that numbers are well formed and agree with each other. It does not look them up in government or bank records.
- Scans and photos need a Groq API key. Without one, or if the AI can't read a scan, it goes to a person.
- India has the most detailed rules. The UK, US, UAE, Singapore, Australia and Germany have tax ID patterns, IBAN check digits and a bank country check. Vendors from any other country go to a person.
- For countries outside India, only the tax ID's pattern is checked, not its check digit.
- Emails are drafted, not sent.
- History is stored on the app's own disk, so it is lost when the hosted app restarts.

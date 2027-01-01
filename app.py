"""The screens. Start with: streamlit run app.py"""

import time
from collections import Counter
from urllib.parse import quote
from uuid import uuid4

import pandas as pd
import streamlit as st

import database
import look
from checks import (BANK_CODES, PAN_HOLDER_LETTER, STATE_CODES, check_formats, docs_for,
                    fields_for)
from countries import ALL_COUNTRIES, ANOTHER, COUNTRIES
from demo_data import SCENARIOS, SEED_VENDORS, load_docs
from documents import read_document
from messages import ask_message, vendor_message
from process import process_vendor, tidy

STATUS_ICON = {"Approved": "✅", "Pending": "⏳", "Rejected": "⛔"}
LEVEL_ICON = {"ok": "✅", "vendor": "✏️", "team": "👀", "reject": "⛔"}
LEVEL_WORDS = {"ok": "Passed", "vendor": "Vendor must fix",
               "team": "Our team must check", "reject": "Reject"}

# Boxes in the Indian form where you choose from a list.
CHOICES = {"company_type": list(PAN_HOLDER_LETTER), "state": sorted(STATE_CODES.values()),
           "bank_name": list(BANK_CODES)}

PAUSE = 0.8     # seconds per stage. The checks are instant; this lets people follow along.

st.set_page_config(page_title="Vendor Check Desk", page_icon="🗂️", layout="wide")
st.html(look.CSS)


def ai_key():
    """The Mistral key is kept in the app's secret settings, never in the code."""
    try:
        return st.secrets.get("MISTRAL_API_KEY", "")
    except FileNotFoundError:           # no secret settings at all
        return ""


# ---------- each visitor gets a private workspace ----------
# Its name is kept in the web address, so refreshing the page keeps the history.

workspace = (st.query_params.get("workspace") or st.session_state.get("workspace")
             or uuid4().hex[:10])
st.session_state["workspace"] = workspace
st.query_params["workspace"] = workspace


def add_sample_history():
    for vendor, files in SEED_VENDORS:
        process_vendor(workspace, vendor, load_docs(files))


if not database.load_runs(workspace):
    add_sample_history()


# ---------- small display helpers ----------

def show_findings(results):
    # Problems first, so nobody has to hunt for them.
    for item in sorted(results, key=lambda item: item["level"] == "ok"):
        st.markdown(f"{LEVEL_ICON[item['level']]} **{item['check']}**: {item['reason']}")


def show_messages(run):
    left, right = st.columns(2)
    with left:
        look.letter("Message to the vendor (draft)", run["message"])
        if run["vendor"]["email"]:
            link = (f"mailto:{run['vendor']['email']}?subject={quote(run['subject'])}"
                    f"&body={quote(run['message'])}")
            st.link_button("Open in my email app", link)
    with right:
        look.letter("Private note for our team", run["note"], team=True)
        st.caption("Fraud concerns appear only here. The vendor never sees this note.")


# ---------- page 1: check a vendor ----------

def box_key(country, field):
    """India and other countries have different boxes, so they get different names."""
    return f"{'india' if country == 'India' else 'abroad'}-{field}"


def fill_form(name=None):
    """Put a demo vendor into the form, or empty it when no name is given."""
    vendor = SCENARIOS[name]["vendor"] if name else {"country": "India"}
    for country in ["India", ANOTHER]:                  # empty every box first
        for field in fields_for(country):
            empty = None if country == "India" and field in CHOICES else ""
            st.session_state[box_key(country, field)] = empty
    for field in fields_for(vendor["country"]):
        if vendor.get(field):
            st.session_state[box_key(vendor["country"], field)] = vendor[field]
    st.session_state["country"] = vendor["country"]
    st.session_state["demo"] = name
    st.session_state["form_number"] = st.session_state.get("form_number", 0) + 1
    st.session_state.pop("last_run", None)


def country_changed():
    st.session_state["demo"] = None     # the demo's documents belong to another country


def page_check():
    form_box = st.empty()               # holds the form, so we can clear it in one go
    if "last_run" in st.session_state:
        show_last_run()
        return

    if "to_run" in st.session_state:    # the form was sent: show the live run instead
        form_box.empty()
        st.session_state["last_run"] = run_live(*st.session_state.pop("to_run"))
        st.button("Check another vendor", on_click=fill_form)
        return

    with form_box.container():
        started, form_values, uploads = show_form()
    if started:
        files = {kind: (file.name, file.getvalue()) for kind, file in uploads.items() if file}
        st.session_state["to_run"] = (form_values, st.session_state.get("demo"), files)
        st.rerun()


def show_last_run():
    run = st.session_state["last_run"]
    st.subheader(run["vendor"]["legal_name"] or "Last run")
    look.verdict(run)
    show_messages(run)
    with st.expander("Every check in this run"):
        show_findings(run["findings"])
    st.button("Check another vendor", on_click=fill_form)


def expected_result(name):
    """The words, and the colour that goes with them."""
    words = SCENARIOS[name]["expect"]
    if name == "Scanned cheque" and not ai_key():
        words = "Pending, waiting on our team"          # nobody can read it for us
    key = "Our team" if "our team" in words else "Vendor" if "vendor" in words else words
    return words, key


def show_demo_cards():
    st.subheader("Try a demo vendor")
    st.caption("Pick a case. It fills in the form and attaches sample documents.")
    demo = st.session_state.get("demo")
    names = list(SCENARIOS)
    for start in range(0, len(names), 4):
        for column, name in zip(st.columns(4), names[start:start + 4]):
            words, key = expected_result(name)
            state = "on" if name == demo else "off"
            with column.container(key=f"card-{state}-{names.index(name)}"):
                st.button(name, on_click=fill_form, args=(name,), type="tertiary")
                look.card_text(SCENARIOS[name]["short"], words.split(",")[0], key)
    if demo:
        look.about_demo(SCENARIOS[demo]["about"], *expected_result(demo))


def show_form():
    look.hero()
    show_demo_cards()
    demo = st.session_state.get("demo")

    st.subheader("Vendor submission")
    st.session_state.setdefault("country", "India")
    country = st.selectbox("Which country is the vendor in?", ALL_COUNTRIES, key="country",
                           on_change=country_changed)
    labels = fields_for(country)
    form_values = {"country": country}

    def box(field):
        key = box_key(country, field)
        if country == "India" and field in CHOICES:
            form_values[field] = st.selectbox(labels[field], CHOICES[field], index=None,
                                              placeholder="Choose", key=key)
        else:
            form_values[field] = st.text_input(labels[field], key=key)
        if field == "tax_id" and country in COUNTRIES:
            rule = COUNTRIES[country]
            st.caption(f"{rule['tax_name']}, like {rule['example']}")

    if country == "India":
        groups = {"Company": ["legal_name", "company_type", "state", "pan"],
                  "Contact and tax": ["contact_name", "email", "phone", "gstin"],
                  "Bank account": ["bank_name", "account_holder", "account_number", "ifsc"]}
    else:
        groups = {"Company": ["legal_name", "tax_id"],
                  "Contact": ["contact_name", "email", "phone"],
                  "Bank account": ["bank_name", "account_holder", "account_number", "swift"]}
    if country == ANOTHER:
        groups["Company"].insert(0, "country_name")

    icons = ["apartment", "person", "account_balance"]
    panels = ["panel-company", "panel-contact", "panel-bank"]
    for column, panel, icon, (title, fields) in zip(st.columns(3), panels, icons, groups.items()):
        with column.container(key=panel):
            st.markdown(f"**:material/{icon}: {title}**")
            for field in fields:
                box(field)

    uploads = {}
    needed = docs_for(country)
    attached = SCENARIOS[demo]["docs"] if demo else {}
    with st.container(key="panel-docs"):
        st.markdown("**:material/description: Documents** (PDF or photo)")
        for column, (kind, label) in zip(st.columns(3), needed.items()):
            number = st.session_state.get("form_number", 0)     # a new form has empty boxes
            uploads[kind] = column.file_uploader(label, type=["pdf", "png", "jpg", "jpeg"],
                                                 key=f"upload-{number}-{country}-{kind}")
            if kind in attached and not uploads[kind]:
                column.caption(f"📎 {attached[kind]} is attached. Upload a file to replace it.")

    # How complete is the form? This updates after every box.
    vendor = tidy(form_values)
    filled = sum(bool(vendor[field]) for field in labels)
    ready = sum(bool(uploads[kind]) or kind in attached for kind in needed)
    slips = [item["reason"] for item in check_formats(vendor) if item["level"] == "vendor"]
    look.readiness(filled, len(labels), ready, len(needed), slips)

    started = st.button("Run the checks", type="primary", key="run", icon=":material/play_arrow:")
    st.caption("This is a public demo. Please don't enter real company or bank details."
               + (" Scans and photos are sent to Mistral AI to be read." if ai_key() else ""))
    return started, form_values, uploads


def read_files(demo, files):
    """Stage 0: turn every document into text, and say how each one was read."""
    docs = {}
    with st.status("Reading the documents", expanded=True) as box:
        if demo:
            kept = {kind: name for kind, name in SCENARIOS[demo]["docs"].items()
                    if kind not in files}
            docs = load_docs(kept, ai_key())
        for kind, (name, content) in files.items():
            docs[kind] = read_document(name, content, ai_key())
        for doc in docs.values():
            if doc["read_by_ai"]:
                st.markdown(f"🔎 **{doc['file']}** is a picture, so AI read it")
            elif doc["text"]:
                st.markdown(f"📄 **{doc['file']}** has text inside")
            else:
                st.markdown(f"👀 **{doc['file']}** could not be read, so a person must look")
        by_ai = sum(doc["read_by_ai"] for doc in docs.values())
        time.sleep(PAUSE)
        box.update(label=f"Reading the documents **{len(docs)} opened, {by_ai} read by AI**",
                   state="complete", expanded=bool(by_ai))
    return docs


def run_live(vendor, demo, files):
    """Run the process and show each stage as it finishes."""
    st.subheader(f"Live run: {vendor['legal_name'] or 'new vendor'}")
    bar = st.progress(0, text="Reading the documents")
    docs = read_files(demo, files)
    finished = []

    def on_stage(stage, question, results):
        finished.append(stage)
        number = len(finished)
        bar.progress(number / 6, text=f"Stage {number} of 6: {stage}")
        issues = sum(item["level"] != "ok" for item in results)
        summary = f"{issues} to look at" if issues else "all passed"
        with st.status(f"{number}. {stage}: {question}", expanded=True) as box:
            show_findings(results)
            time.sleep(PAUSE)
            box.update(label=f"{number}. {stage}: {question} **{summary}**",
                       state="error" if issues else "complete", expanded=bool(issues))

    run = process_vendor(workspace, vendor, docs, on_stage)
    bar.progress(1.0, text="Stage 6 of 6: Decision")
    st.markdown("#### 6. Decision")
    look.verdict(run)
    show_messages(run)
    return run


# ---------- page 2: dashboard ----------

def page_dashboard():
    runs = database.load_runs(workspace)
    latest = {}
    for run in runs:                    # newest first, so keep the first one seen
        latest.setdefault(run["case_id"], run)
    cases = list(latest.values())

    def count(status, waiting=None):
        return sum(run["status"] == status and waiting in (None, run["waiting_on"])
                   for run in cases)

    st.subheader("Dashboard")
    look.numbers([
        (len(cases), "Vendors", None),
        (count("Approved"), "Approved", "Approved"),
        (count("Pending", "Vendor"), "Waiting on vendor", "Vendor"),
        (count("Pending", "Our team"), "Waiting on our team", "Our team"),
        (count("Rejected"), "Rejected", "Rejected"),
    ])

    st.subheader("Every run")
    wanted = st.segmented_control("Show", ["All", "Approved", "Pending", "Rejected"],
                                  default="All", label_visibility="collapsed")
    shown = [run for run in runs if wanted in (None, "All", run["status"])]
    st.dataframe(pd.DataFrame([{
        "Case": run["case_id"], "Attempt": run["attempt"],
        "Vendor": run["vendor"]["legal_name"] or "(blank)",
        "Status": f"{STATUS_ICON[run['status']]} {run['status']}",
        "Waiting on": "" if run["waiting_on"] == "Nobody" else run["waiting_on"],
        "Time": run["created"],
    } for run in shown], columns=["Case", "Attempt", "Vendor", "Status", "Waiting on", "Time"]),
        hide_index=True, width="stretch")

    st.subheader("Open a run")
    names = {run["id"]: f"{run['case_id']}, attempt {run['attempt']}: "
                        f"{run['vendor']['legal_name'] or '(blank)'} ({run['status']})"
             for run in runs}
    chosen = st.selectbox("Run", list(names), format_func=names.get,
                          label_visibility="collapsed")
    show_details(next(run for run in runs if run["id"] == chosen), latest)

    st.subheader("What goes wrong most")
    problems = [item["check"] for run in runs for item in run["findings"]
                if item["level"] != "ok"]
    look.bars(Counter(problems).most_common())


def show_details(run, latest):
    look.verdict(run)
    if run["reviewer"]:
        st.markdown(f"🧑‍💼 {run['reviewer']}")

    is_latest = latest[run["case_id"]]["id"] == run["id"]
    if run["status"] == "Pending" and run["waiting_on"] == "Our team" and is_latest:
        review(run)

    show_messages(run)
    with st.expander("Audit trail: every check in this run"):
        st.dataframe(pd.DataFrame([{
            "Stage": item["stage"], "Check": item["check"],
            "Result": f"{LEVEL_ICON[item['level']]} {LEVEL_WORDS[item['level']]}",
            "Why": item["reason"],
        } for item in run["findings"]]), hide_index=True, width="stretch")


def review(run):
    """A person decides. What they write is saved in the audit trail."""
    with st.container(key="panel-review"):
        st.markdown("**:material/gavel: This case needs a person to decide**")
        choice = st.segmented_control("Your decision", ["Approve", "Ask the vendor", "Reject"],
                                      key=f"choice-{run['id']}")
        if not choice:
            return
        if choice == "Ask the vendor":
            words = st.text_area("What should the vendor send? They will read exactly this.",
                                 placeholder="Please send a letter from your bank that confirms "
                                             "the new account.", key=f"ask-{run['id']}")
        else:
            words = st.text_input("What did you check? Only our team will read this.",
                                  placeholder="Called the original number and confirmed the change",
                                  key=f"why-{run['id']}")
        if not st.button(f"Confirm: {choice}", type="primary"):
            return
        words = words.strip()
        if not words:
            st.error("Write something first. It is saved in the audit trail.")
            return

    if choice == "Ask the vendor":
        subject, message = ask_message(run["vendor"], run["case_id"], words)
        database.save_review(run["id"], "Pending", "Vendor", "More details requested",
                             words, subject, message)
    else:
        status = "Approved" if choice == "Approve" else "Rejected"
        subject, message = vendor_message(run["vendor"], run["case_id"], status, run["findings"])
        database.save_review(run["id"], status, "Nobody", status, words, subject, message)
    st.rerun()


# ---------- page 3: the rules ----------

def page_rules():
    st.subheader("How it decides")
    st.markdown("""
| Stage | Question |
|---|---|
| 1. Completeness | Is anything missing? |
| 2. Validity | Is each detail valid on its own? |
| 3. Documents | Do the documents back up the form? |
| 4. Consistency | Do the details agree with each other? |
| 5. History | Have we seen any of this before? |
| 6. Decision | Approve, wait or reject? |

**The strictest finding wins:**

| If any check says | Status | Who acts next |
|---|---|---|
| ⛔ The details contradict each other | Rejected | Nobody |
| 👀 A person should look | Pending | Our team |
| ✏️ The vendor can fix it | Pending | Vendor |
| ✅ Everything passed | Approved | Nobody |
""")
    st.subheader("Design choices")
    st.markdown("""
- **Every stage always runs.** The vendor gets one message with everything to fix.
- **A likely typing mistake is not fraud.** If the PAN and the GSTIN differ by 1 or 2 characters, we ask the vendor to check. If they are completely different, we reject.
- **The vendor is never told which fraud check failed.** That goes only in the private note.
- **When bank details change, we call the old phone number.** A fraudster can give us a new one.
- **AI reads, rules decide.** Mistral OCR turns scans and photos into text. It never sees the form and never decides. Fixed rules do, so every answer has a reason.
- **If an AI-read number doesn't match, a person looks.** The AI may have misread it, so we don't blame the vendor yet.
- **Sending the form again can't skip a review.** If our team still has to check a changed bank account, the next attempt waits too.
""")
    st.subheader("Assumptions")
    st.markdown("""
- **India** has the most detailed rules, because a GSTIN contains the company's PAN.
- **The UK, US, UAE, Singapore, Australia and Germany** have their own tax ID pattern. We also check the IBAN's check digits where the country uses one, and that the bank is in the same country.
- **For any other country** we have no tax ID rule, so a person checks that vendor.
- We check that numbers are well formed and agree with each other. We don't look them up in the government's or a bank's records. A real system should do that next.
- If a scan can't be read at all, a person checks it.
""")


# ---------- layout ----------

page = st.navigation([
    st.Page(page_check, title="Check a vendor", icon="📝", default=True),
    st.Page(page_dashboard, title="Dashboard", icon="📊"),
    st.Page(page_rules, title="How it decides", icon="📖"),
])

with st.sidebar:
    st.markdown("#### 🗂️ Vendor Check Desk")
    if st.button("Reset demo data", help="Clears your runs and brings back the 3 sample vendors"):
        database.clear(workspace)
        add_sample_history()
        fill_form()
        st.rerun()
    st.caption("🔎 AI scan reading is on" if ai_key() else
               "🔎 AI scan reading is off. Scans go to a person.")
    st.caption("All vendors, people and documents here are fictional.")

page.run()

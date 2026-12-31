"""The screens. Start with: streamlit run app.py"""

import time
from urllib.parse import quote
from uuid import uuid4

import pandas as pd
import streamlit as st

import database
from checks import BANK_CODES, PAN_HOLDER_LETTER, REQUIRED_DOCS, REQUIRED_FIELDS, STATE_CODES
from demo_data import SCENARIOS, SEED_VENDORS, load_docs
from documents import read_document
from messages import vendor_message
from process import process_vendor

STATUS_ICON = {"Approved": "✅", "Pending": "⏳", "Rejected": "⛔"}
LEVEL_ICON = {"ok": "✅", "vendor": "✏️", "team": "👀", "reject": "⛔"}
LEVEL_WORDS = {"ok": "Passed", "vendor": "Vendor must fix",
               "team": "Our team must check", "reject": "Reject"}

PAUSE = 0.8     # seconds per stage. The checks are instant; this lets people follow along.

st.set_page_config(page_title="Vendor Check Desk", page_icon="🗂️", layout="wide")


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

def show_status(run):
    text = f"{STATUS_ICON[run['status']]} **{run['status']}**"
    if run["waiting_on"] != "Nobody":
        text += f", waiting on **{run['waiting_on'].lower()}**"
    text += f"  ·  {run['case_id']}, attempt {run['attempt']}"
    box = {"Approved": st.success, "Pending": st.warning, "Rejected": st.error}
    box[run["status"]](text)


def show_findings(results):
    # Problems first, so nobody has to hunt for them.
    for item in sorted(results, key=lambda item: item["level"] == "ok"):
        st.markdown(f"{LEVEL_ICON[item['level']]} **{item['check']}**: {item['reason']}")


def show_messages(run):
    left, right = st.columns(2)
    with left:
        st.markdown("**Message to the vendor** (draft)")
        st.code(run["message"], language=None, wrap_lines=True)
        if run["vendor"]["email"]:
            link = (f"mailto:{run['vendor']['email']}?subject={quote(run['subject'])}"
                    f"&body={quote(run['message'])}")
            st.link_button("Open in my email app", link)
    with right:
        st.markdown("**Private note for our team**")
        st.code(run["note"], language=None, wrap_lines=True)
        st.caption("Fraud concerns appear only here. The vendor never sees this note.")


# ---------- page 1: check a vendor ----------

def fill_form(name=None):
    """Put a demo vendor into the form, or empty it when no name is given."""
    vendor = SCENARIOS[name]["vendor"] if name else {}
    for field in REQUIRED_FIELDS:
        st.session_state[f"form-{field}"] = vendor.get(field) or (
            None if field in ("company_type", "state", "bank_name") else "")
    st.session_state["demo"] = name
    st.session_state.pop("last_run", None)


def page_check():
    form_box = st.empty()               # holds the form, so we can clear it in one go
    if "last_run" in st.session_state:
        show_last_run()
        return

    if "to_run" in st.session_state:    # the form was sent: show the live run instead
        form_box.empty()
        vendor, docs = st.session_state.pop("to_run")
        st.session_state["last_run"] = run_live(vendor, docs)
        st.button("Check another vendor", on_click=fill_form)
        return

    with form_box.container():
        started, form_values, uploads = show_form()
    if started:
        demo = st.session_state.get("demo")
        docs = load_docs(SCENARIOS[demo]["docs"]) if demo else {}
        for kind, file in uploads.items():
            if file:
                docs[kind] = read_document(file.name, file.getvalue())
        st.session_state["to_run"] = (form_values, docs)
        st.rerun()


def show_last_run():
    run = st.session_state["last_run"]
    st.subheader(run["vendor"]["legal_name"] or "Last run")
    show_status(run)
    show_messages(run)
    with st.expander("Every check in this run"):
        show_findings(run["findings"])
    st.button("Check another vendor", on_click=fill_form)


def show_form():
    st.subheader("Try a demo vendor")
    st.caption("Each one fills in the form and attaches sample documents. You can edit "
               "anything before you run it.")
    for column, name in zip(st.columns(len(SCENARIOS)), SCENARIOS):
        column.button(name, on_click=fill_form, args=(name,), width="stretch")

    demo = st.session_state.get("demo")
    if demo:
        st.info(f"**{demo}** · {SCENARIOS[demo]['about']}\n\n"
                f"Expected result: **{SCENARIOS[demo]['expect']}**")

    st.subheader("Vendor submission")
    form_values = {}

    def text(column, field):
        form_values[field] = column.text_input(REQUIRED_FIELDS[field], key=f"form-{field}")

    def choice(column, field, options):
        form_values[field] = column.selectbox(REQUIRED_FIELDS[field], options, index=None,
                                              placeholder="Choose", key=f"form-{field}")

    with st.form("vendor"):
        one, two, three = st.columns(3)
        one.markdown("**Company**")
        text(one, "legal_name")
        choice(one, "company_type", list(PAN_HOLDER_LETTER))
        choice(one, "state", sorted(STATE_CODES.values()))
        text(one, "pan")
        two.markdown("**Contact and tax**")
        text(two, "contact_name")
        text(two, "email")
        text(two, "phone")
        text(two, "gstin")
        three.markdown("**Bank account**")
        choice(three, "bank_name", list(BANK_CODES))
        text(three, "account_holder")
        text(three, "account_number")
        text(three, "ifsc")

        st.markdown("**Documents (PDF)**")
        uploads = {}
        for column, (kind, label) in zip(st.columns(3), REQUIRED_DOCS.items()):
            uploads[kind] = column.file_uploader(label, type="pdf", key=f"upload-{kind}")
            if demo and kind in SCENARIOS[demo]["docs"]:
                column.caption(f"📎 {SCENARIOS[demo]['docs'][kind]} is attached. "
                               "Upload a file to replace it.")
        st.caption("This is a public demo. Please don't enter real company or bank details.")
        started = st.form_submit_button("Run the checks", type="primary")
    return started, form_values, uploads


def run_live(vendor, docs):
    """Run the process and show each stage as it finishes."""
    st.subheader(f"Live run: {vendor['legal_name'] or 'new vendor'}")
    bar = st.progress(0, text="Starting")
    time.sleep(PAUSE)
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
    show_status(run)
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

    boxes = st.columns(5)
    boxes[0].metric("Vendors", len(cases))
    boxes[1].metric("Approved", count("Approved"))
    boxes[2].metric("Waiting on vendor", count("Pending", "Vendor"))
    boxes[3].metric("Waiting on our team", count("Pending", "Our team"))
    boxes[4].metric("Rejected", count("Rejected"))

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
    counts = pd.Series(problems, dtype=str).value_counts().rename_axis("Check")
    st.dataframe(counts.reset_index(name="Times"), hide_index=True, width="stretch",
                 column_config={"Times": st.column_config.ProgressColumn(
                     format="%d", min_value=0, max_value=max(problems.count(p) for p in problems))})


def show_details(run, latest):
    show_status(run)
    if run["reviewer"]:
        st.markdown(f"🧑‍💼 {run['reviewer']}")

    is_latest = latest[run["case_id"]]["id"] == run["id"]
    if run["status"] == "Pending" and run["waiting_on"] == "Our team" and is_latest:
        with st.form(f"review-{run['id']}"):
            st.markdown("**This case needs a person to decide**")
            reason = st.text_input("What did you check?",
                                   placeholder="Called the original number and confirmed the change")
            yes, no, _ = st.columns([1, 1, 3])
            approve = yes.form_submit_button("Approve", type="primary", width="stretch")
            reject = no.form_submit_button("Reject", width="stretch")
        if approve or reject:
            if not reason.strip():
                st.error("Write what you checked first. It is saved in the audit trail.")
            else:
                status = "Approved" if approve else "Rejected"
                subject, message = vendor_message(run["vendor"], run["case_id"], status,
                                                  run["findings"])
                database.save_review(run["id"], status, reason.strip(), subject, message)
                st.rerun()

    show_messages(run)
    with st.expander("Audit trail: every check in this run"):
        st.dataframe(pd.DataFrame([{
            "Stage": item["stage"], "Check": item["check"],
            "Result": f"{LEVEL_ICON[item['level']]} {LEVEL_WORDS[item['level']]}",
            "Why": item["reason"],
        } for item in run["findings"]]), hide_index=True, width="stretch")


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
- **Fixed rules decide, not an AI model.** The same input always gives the same answer, and every answer has a reason.
""")
    st.subheader("Assumptions")
    st.markdown("""
- Vendors are Indian businesses registered for GST.
- We check that numbers are well formed and agree with each other. We don't look them up in the government's or a bank's records. A real system should do that next.
- Scanned documents have no readable text, so a person checks them.
""")


# ---------- layout ----------

st.markdown("## 🗂️ Vendor Check Desk")
st.caption("Checks a new vendor's details and documents, decides, and explains why.")

page = st.navigation([
    st.Page(page_check, title="Check a vendor", icon="📝", default=True),
    st.Page(page_dashboard, title="Dashboard", icon="📊"),
    st.Page(page_rules, title="How it decides", icon="📖"),
])

with st.sidebar:
    if st.button("Reset demo data", help="Clears your runs and brings back the 3 sample vendors"):
        database.clear(workspace)
        add_sample_history()
        fill_form()
        st.rerun()
    st.caption("All vendors, people and documents here are fictional.")

page.run()

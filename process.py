"""Join the pieces: take a submission, run the stages, decide, write, save."""

from checks import decide, find_previous, run_stages
from database import load_runs, save_run
from messages import team_note, vendor_message

UPPER = ["pan", "gstin", "ifsc", "tax_id", "swift", "account_number"]
NO_SPACES = [*UPPER, "phone", "email"]


def tidy(vendor):
    """Remove extra spaces and use capitals for ID numbers."""
    tidy_vendor = {}
    for field, value in vendor.items():
        value = (value or "").strip()
        if field in NO_SPACES:
            value = value.replace(" ", "")
        if field in UPPER:
            value = value.upper()
        if field == "tax_id":           # some countries write 12-3456789
            value = value.replace("-", "")
        tidy_vendor[field] = value
    return tidy_vendor


def process_vendor(workspace, vendor, docs, on_stage=None):
    """Run the whole process. on_stage is called as each stage finishes."""
    vendor = tidy(vendor)
    history = load_runs(workspace)
    previous = find_previous(vendor, history)

    if previous:                        # same business: keep its case number
        case_id, attempt = previous["case_id"], previous["attempt"] + 1
    else:
        case_id = f"VO-{1001 + len({run['case_id'] for run in history})}"
        attempt = 1

    findings = []
    for stage, question, results in run_stages(vendor, docs, history):
        for item in results:
            item["stage"] = stage
        findings.extend(results)
        if on_stage:
            on_stage(stage, question, results)

    status, waiting_on = decide(findings)
    subject, message = vendor_message(vendor, case_id, status, findings)
    run = {
        "case_id": case_id, "attempt": attempt, "status": status,
        "waiting_on": waiting_on, "vendor": vendor, "findings": findings,
        "subject": subject, "message": message,
        "note": team_note(status, waiting_on, findings),
    }
    save_run(workspace, run)
    return run

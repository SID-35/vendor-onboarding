"""
Write the two messages.

The vendor message says only what the vendor needs to do.
The team note says everything, including any fraud concern.
Keeping them apart means we never tell a fraudster which check caught them.
"""


def vendor_message(vendor, case_id, status, findings):
    name = vendor["contact_name"] or "there"
    company = vendor["legal_name"] or "your company"
    asks = [item["ask"] for item in findings if item["ask"]]
    needs_team = any(item["level"] == "team" for item in findings)

    if status == "Approved":
        body = (f"Good news: {company} is approved as a vendor. "
                "You can now send us invoices. You don't need to do anything else.")
    elif status == "Rejected":
        body = (f"Thank you for applying. We can't set up {company} as a vendor "
                "with the details we received.\n\n"
                "If you think this is a mistake, reply to this email and our "
                "procurement team will look at it again.")
    elif asks:
        steps = "\n".join(f"{number}. {ask}" for number, ask in enumerate(asks, start=1))
        word = "this" if len(asks) == 1 else f"these {len(asks)} things"
        body = (f"Thank you for applying to become a vendor. To finish setting up {company}, "
                f"we need {word} from you:\n\n{steps}\n\n"
                "Send the form again with the corrections. "
                "You can keep everything else the same.")
        if needs_team:
            body += "\n\nOur team is also reviewing your application and may call you."
    else:
        body = (f"Thank you. We have the details for {company} and our team is reviewing them. "
                "You don't need to send anything now. We may call you to confirm a few details.")

    subject = f"Your vendor application {case_id}"
    return subject, f"Hello {name},\n\n{body}\n\nCase number: {case_id}\nProcurement team"


def team_note(status, waiting_on, findings):
    problems = [item for item in findings if item["level"] != "ok"]
    if not problems:
        return "Every check passed. No action needed."
    lines = []
    for item in problems:
        lines.append(f"{item['check']}: {item['reason']}")
        if item["action"]:
            lines.append(f"   Action: {item['action']}")
    if waiting_on == "Vendor":
        lines.append("Waiting on the vendor. No action needed from us.")
    return "\n".join(lines)


def ask_message(vendor, case_id, request):
    """A reviewer needs one more thing. Only what they typed for the vendor is sent."""
    name = vendor["contact_name"] or "there"
    company = vendor["legal_name"] or "your company"
    return (f"Your vendor application {case_id}",
            f"Hello {name},\n\nThank you for your patience. Our team has looked at the "
            f"application for {company}, and we need one more thing from you:\n\n{request}\n\n"
            f"Send the form again when it is ready.\n\n"
            f"Case number: {case_id}\nProcurement team")

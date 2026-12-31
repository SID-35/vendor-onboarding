"""Run with: python -m pytest"""

import pytest

import database
from checks import gstin_check_letter, names_match, valid_gstin
from demo_data import MANGO, SCENARIOS, SEED_VENDORS, load_docs
from process import process_vendor


@pytest.fixture(autouse=True)
def fresh_database(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_FILE", str(tmp_path / "test.db"))
    for vendor, files in SEED_VENDORS:
        process_vendor("test", vendor, load_docs(files))


def run(name, **changes):
    case = SCENARIOS[name]
    return process_vendor("test", {**case["vendor"], **changes}, load_docs(case["docs"]))


def problems(result):
    return [item["check"] for item in result["findings"] if item["level"] != "ok"]


def test_seed_history():
    assert [r["status"] for r in database.load_runs("test")] == ["Pending", "Approved", "Approved"]


def test_happy_path():
    result = run("Happy path")
    assert result["status"] == "Approved" and problems(result) == []


def test_wrong_document_asks_for_everything_at_once():
    result = run("1. Wrong document")
    assert (result["status"], result["waiting_on"]) == ("Pending", "Vendor")
    assert problems(result) == ["Phone number", "Cancelled cheque or bank letter"]
    assert "1." in result["message"] and "2." in result["message"]


def test_pan_hidden_in_gstin():
    result = run("2. Mismatched IDs")
    assert result["status"] == "Rejected"
    assert problems(result) == ["PAN inside the GSTIN"]
    assert "PAN" not in result["message"] and "GST" not in result["message"]


def test_shared_bank_account():
    result = run("3. Shared account")
    assert result["status"] == "Rejected" and problems(result) == ["Shared bank account"]
    assert "Harbour" not in result["message"] and "bank" not in result["message"].lower()
    assert "Harbour" in result["note"]


def test_bank_switch_calls_the_original_number():
    result = run("4. Bank switch")
    assert (result["status"], result["waiting_on"]) == ("Pending", "Our team")
    assert result["attempt"] == 2 and result["case_id"] == "VO-1003"
    assert problems(result) == ["Change of bank details"]
    assert "9884012345" in result["note"] and "9003344556" not in result["note"]
    assert "bank" not in result["message"].lower()


def test_same_vendor_can_fix_and_be_approved():
    run("Happy path", phone="")
    result = run("Happy path")
    assert result["status"] == "Approved" and result["attempt"] == 2


def test_approved_vendor_sent_twice():
    run("Happy path")
    assert problems(run("Happy path")) == ["Duplicate application"]


def test_small_pan_typo_is_not_rejected():
    result = run("Happy path", pan="QZBCB2246P")
    assert (result["status"], result["waiting_on"]) == ("Pending", "Vendor")


def test_personal_bank_account():
    assert "Bank account name" in problems(run("Happy path", account_holder="Rahul Shah"))


def test_blank_form_does_not_crash():
    result = process_vendor("test", {field: "" for field in MANGO}, {})
    assert result["status"] == "Pending" and len(problems(result)) == 15


def test_blank_pan_on_resubmission_is_not_a_shared_account():
    run("Happy path", phone="")
    assert "Shared bank account" not in problems(run("Happy path", pan=""))


def test_scanned_document_goes_to_a_person():
    docs = load_docs(SCENARIOS["Happy path"]["docs"])
    docs["pan"]["text"] = ""
    assert process_vendor("test", MANGO, docs)["waiting_on"] == "Our team"


def test_helpers():
    assert gstin_check_letter("27AAPFU0939F1Z") == "V"
    assert not valid_gstin("27AAPFU0939F1ZA")
    assert names_match("ABC Foods Pvt. Ltd.", "ABC FOODS PRIVATE LIMITED")
    assert not names_match("ABC Foods Private Limited", "Rahul Traders")
    assert not names_match("ABC Foods Private Limited", "ABD Foods Private Limited")
    assert not names_match("ABC Foods LLP", "ABC Foods Private Limited")

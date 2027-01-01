"""Run with: python -m pytest"""

import pytest

import database
from checks import gstin_check_letter, names_match, valid_gstin
from countries import COUNTRIES, tax_id_fits, valid_iban
from demo_data import FERNHOLLOW, MANGO, SCENARIOS, SEED_VENDORS, load_docs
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
    result = process_vendor("test", {**{field: "" for field in MANGO}, "country": "India"}, {})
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


def test_uk_vendor_is_approved():
    result = run("UK vendor")
    assert result["status"] == "Approved" and problems(result) == []


def test_tax_id_from_another_country():
    result = run("Wrong country tax ID")
    assert (result["status"], result["waiting_on"]) == ("Pending", "Vendor")
    assert problems(result) == ["Tax ID fits the country"]
    assert "United Kingdom" in result["note"]


def test_bank_in_another_country_goes_to_a_person():
    result = run("UK vendor", swift="ZZZZLT21")
    assert result["waiting_on"] == "Our team" and "Bank country" in problems(result)
    assert "LT" not in result["message"]


def test_unknown_country_goes_to_a_person():
    result = run("UK vendor", country="Another country", country_name="Kenya")
    assert result["waiting_on"] == "Our team" and "Kenya" in result["note"]


def test_blank_form_from_abroad_does_not_crash():
    for country in [*COUNTRIES, "Another country"]:
        blank = {**{field: "" for field in FERNHOLLOW}, "country": country, "country_name": ""}
        assert process_vendor("test", blank, {})["status"] == "Pending"


def test_each_country_example_fits_its_own_rule():
    for country, rule in COUNTRIES.items():
        example = rule["example"].replace("-", "").replace(" ", "")
        assert [name for name in COUNTRIES if tax_id_fits(name, example)] == [country]


def test_iban_check_digits():
    assert valid_iban("GB82WEST12345698765432", 22) and valid_iban("DE89370400440532013000", 22)
    assert valid_iban("AE070331234567890123456", 23)
    assert not valid_iban("GB82WEST12345698765423", 22)


def test_same_vendor_abroad_is_recognised():
    run("UK vendor")
    assert problems(run("UK vendor")) == ["Duplicate application"]

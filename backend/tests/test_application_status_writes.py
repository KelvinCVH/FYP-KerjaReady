import re
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
SOURCES = [*(BACKEND / "functions").rglob("*.py"), *(BACKEND / "layers").rglob("*.py")]
SENDER = BACKEND / "functions" / "send-decision-email" / "send_decision_email.py"


def files_matching(pattern):
    found = re.compile(pattern, re.IGNORECASE)
    return sorted(path.name for path in SOURCES if found.search(path.read_text(encoding="utf-8")))


def test_only_the_decision_function_and_the_email_sender_change_an_application():
    assert files_matching(r"\bUPDATE\s+applications\b") == ["decide_application.py", "send_decision_email.py"]


def test_only_the_decision_function_sets_a_status_or_reason():
    assert files_matching(r"\bUPDATE\s+applications\b(\s+\w+)?\s+SET\s+status\b") == ["decide_application.py"]
    assert files_matching(r"\bdecision_reason\s*=") == ["decide_application.py"]


def test_the_email_sender_only_records_that_its_email_was_sent():
    updates = re.findall(r"\bUPDATE\s+applications\b[^\"]*", SENDER.read_text(encoding="utf-8"))
    assert [" ".join(update.split()) for update in updates] == [
        "UPDATE applications SET decision_emailed_at = now() "
        "WHERE application_id = :application_id AND decision_emailed_at IS NULL"
    ]


def test_only_applying_adds_an_application():
    assert files_matching(r"\bINSERT\s+INTO\s+applications\b") == ["apply_to_listing.py"]


def test_no_function_deletes_an_application():
    assert files_matching(r"\bDELETE\s+FROM\s+applications\b") == []

import re
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
SOURCES = [*(BACKEND / "functions").rglob("*.py"), *(BACKEND / "layers").rglob("*.py")]


def files_matching(pattern):
    found = re.compile(pattern, re.IGNORECASE)
    return sorted(path.name for path in SOURCES if found.search(path.read_text(encoding="utf-8")))


def test_only_the_decision_function_changes_an_application():
    assert files_matching(r"\bUPDATE\s+applications\b") == ["decide_application.py"]


def test_only_applying_adds_an_application():
    assert files_matching(r"\bINSERT\s+INTO\s+applications\b") == ["apply_to_listing.py"]


def test_no_function_deletes_an_application():
    assert files_matching(r"\bDELETE\s+FROM\s+applications\b") == []

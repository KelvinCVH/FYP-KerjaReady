import re
from pathlib import Path

from kerjaready_shared import decision_reasons

FRONTEND_REASONS = Path(__file__).resolve().parents[2] / "frontend" / "src" / "lib" / "decisionReasons.ts"


def typescript_source():
    return FRONTEND_REASONS.read_text(encoding="utf-8")


def typescript_number(name):
    match = re.search(rf"export const {name} = (\d+);", typescript_source())
    assert match, f"{name} not found in {FRONTEND_REASONS.name}"
    return int(match.group(1))


def test_the_rejection_reasons_match_the_frontend_in_order():
    match = re.search(r"export const REJECTION_REASONS = \[(.*?)\] as const;", typescript_source(), re.DOTALL)
    assert match, f"REJECTION_REASONS not found in {FRONTEND_REASONS.name}"
    assert tuple(re.findall(r'"([^"]+)"', match.group(1))) == decision_reasons.REJECTION_REASONS


def test_other_and_the_note_limit_match_the_frontend():
    assert typescript_number("OTHER_REASON") == decision_reasons.OTHER
    assert typescript_number("NOTE_MAX") == decision_reasons.NOTE_MAX


def test_other_is_the_last_reason():
    assert decision_reasons.REJECTION_REASONS[decision_reasons.OTHER] == "Other"
    assert decision_reasons.OTHER == len(decision_reasons.REJECTION_REASONS) - 1

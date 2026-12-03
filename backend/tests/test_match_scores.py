import pytest

from conftest import USER_ID, FakeDatabase
from kerjaready_shared import match_scores

RESUME_ROW = {"resume_id": 331, "file_name": "Nurul_Aina_Resume_v3.pdf", "assessed_at": "2026-11-17T08:12:00Z"}


@pytest.mark.parametrize(
    ("evidenced", "required", "percent"),
    [
        (1, 8, 13),
        (3, 8, 38),
        (5, 8, 63),
        (8, 8, 100),
        (0, 8, 0),
        (10, 14, 71),
        (5, 6, 83),
        (1, 3, 33),
        (2, 3, 67),
        (1, 2, 50),
        (1, 200, 1),
        (1, 201, 0),
    ],
)
def test_the_percent_is_rounded_half_up_to_a_whole_number(evidenced, required, percent):
    assert match_scores.match_percent(evidenced, required) == percent


def test_half_up_differs_from_bankers_rounding():
    assert round(12.5) == 12
    assert match_scores.match_percent(1, 8) == 13


@pytest.mark.parametrize("required", [0, -1])
def test_a_listing_without_skills_scores_zero(required):
    assert match_scores.match_percent(0, required) == 0


def test_the_match_score_carries_the_counts_behind_the_percent():
    assert match_scores.match_score(10, 14) == {"percent": 71, "evidenced_count": 10, "required_count": 14}
    assert match_scores.match_score(0, 0) == {"percent": 0, "evidenced_count": 0, "required_count": 0}


def test_the_latest_assessed_resume_is_the_newest_finished_and_rated_one_of_this_candidate():
    sql = match_scores.LATEST_ASSESSED_RESUME
    assert "FROM resumes r" in sql
    assert "JOIN resume_ratings rr ON rr.resume_id = r.resume_id" in sql
    assert "WHERE r.candidate_id = CAST(:user_id AS uuid) AND r.status = 'done'" in sql
    assert "ORDER BY r.resume_id DESC" in sql
    assert "LIMIT 1" in sql
    assert "rr.rated_at" in sql


def test_the_lookup_sends_only_the_signed_in_user(monkeypatch):
    database = FakeDatabase(lambda sql, params: [RESUME_ROW])
    monkeypatch.setattr(match_scores, "run_query", database)

    assert match_scores.latest_assessed_resume(USER_ID) == RESUME_ROW
    assert database.queries == [(match_scores.LATEST_ASSESSED_RESUME, {"user_id": USER_ID})]


def test_the_lookup_returns_none_without_an_assessed_resume(monkeypatch):
    monkeypatch.setattr(match_scores, "run_query", FakeDatabase())
    assert match_scores.latest_assessed_resume(USER_ID) is None


def test_the_lookup_never_selects_resume_text():
    selected = match_scores.LATEST_ASSESSED_RESUME.split("FROM resumes", 1)[0]
    for column in ("extracted_text", "s3_key", "evidence_excerpt"):
        assert column not in selected


def test_the_summary_drops_the_resume_id():
    assert match_scores.resume_summary(RESUME_ROW) == {
        "file_name": "Nurul_Aina_Resume_v3.pdf",
        "assessed_at": "2026-11-17T08:12:00Z",
    }
    assert match_scores.resume_summary(None) is None

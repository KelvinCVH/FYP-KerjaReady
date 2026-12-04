import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function
from kerjaready_shared import match_scores

get_open_listing = load_function("get-open-listing")
ROUTE = "GET /candidate/listings/{listing_id}"
NO_LONGER_AVAILABLE = {"message": "This listing is no longer available."}

LISTING_ROW = {
    "listing_id": 12,
    "title": "Junior Backend Developer",
    "company_name": "Nexa Logistics Sdn Bhd",
    "role_title": "Backend Developer",
    "location": "Selangor",
    "employment_type": "full_time",
    "posted_at": "2026-12-02T06:46:38Z",
    "description": "We are looking for a Junior Backend Developer.\n\nWhat you will do\nBuild REST APIs.",
}

SKILL_ROWS = [{"name": "AWS"}, {"name": "Docker"}, {"name": "Python"}]


def database_with(row=LISTING_ROW, skills=SKILL_ROWS, resume=None, scored_skills=None):
    def answer(sql, params):
        if sql == get_open_listing.OPEN_LISTING:
            return [row] if row and params["listing_id"] == row["listing_id"] else []
        if sql == get_open_listing.LISTING_SKILLS:
            return skills
        if sql == match_scores.LATEST_ASSESSED_RESUME:
            return [resume] if resume else []
        if sql == get_open_listing.SCORED_LISTING_SKILLS:
            return scored_skills if scored_skills is not None else []
        raise AssertionError(f"Unexpected query: {sql}")
    return FakeDatabase(answer)


def event(listing_id="12", group="candidate", path=True, query=None):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    result = {"routeKey": ROUTE, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}
    if path:
        result["pathParameters"] = {"listing_id": listing_id}
    if query is not None:
        result["queryStringParameters"] = query
    return result


def call(monkeypatch, database, **options):
    monkeypatch.setattr(get_open_listing, "run_query", database)
    monkeypatch.setattr(get_open_listing.match_scores, "run_query", database)
    response = get_open_listing.handler(event(**options), None)
    return response["statusCode"], response["body"]


def test_the_listing_comes_back_with_its_fields_and_skills(monkeypatch):
    status, body = call(monkeypatch, database_with())

    assert status == 200
    assert json.loads(body) == {
        "listing": {**LISTING_ROW, "skills": ["AWS", "Docker", "Python"], "application": None},
        "resume": None,
    }


def test_skills_are_read_in_alphabetical_order_for_this_listing(monkeypatch):
    database = database_with()
    call(monkeypatch, database)

    assert [sql for sql, _ in database.queries] == [
        get_open_listing.OPEN_LISTING,
        match_scores.LATEST_ASSESSED_RESUME,
        get_open_listing.LISTING_SKILLS,
    ]
    assert database.queries[0][1] == {"listing_id": 12, "user_id": USER_ID}
    assert database.queries[2][1] == {"listing_id": 12}
    assert "ORDER BY s.name" in get_open_listing.LISTING_SKILLS


def test_a_listing_without_skills_gets_an_empty_list(monkeypatch):
    status, body = call(monkeypatch, database_with(skills=[]))
    assert status == 200 and json.loads(body)["listing"]["skills"] == []


def test_only_an_open_listing_is_read():
    sql = get_open_listing.OPEN_LISTING
    assert "WHERE jl.listing_id = :listing_id AND jl.status = 'open'" in sql
    assert "JOIN users u ON u.user_id = jl.recruiter_id" in sql


def test_a_closed_or_missing_listing_gives_404_without_reading_skills(monkeypatch):
    database = database_with(row=None)
    status, body = call(monkeypatch, database)

    assert status == 404 and json.loads(body) == NO_LONGER_AVAILABLE
    assert [sql for sql, _ in database.queries] == [get_open_listing.OPEN_LISTING]


@pytest.mark.parametrize("listing_id", ["abc", "0", "-3", "1.5", "", "²", "007", "1" * 19, None])
def test_an_invalid_id_gives_404_without_a_query(monkeypatch, listing_id):
    database = database_with()
    status, body = call(monkeypatch, database, listing_id=listing_id)

    assert status == 404 and json.loads(body) == NO_LONGER_AVAILABLE
    assert database.queries == []


def test_no_path_parameters_gives_404_without_a_query(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, path=False)
    assert status == 404 and database.queries == []


def test_closed_missing_and_invalid_give_the_identical_response(monkeypatch):
    closed = call(monkeypatch, database_with(row=None), listing_id="12")
    missing = call(monkeypatch, database_with(), listing_id="99")
    invalid = call(monkeypatch, database_with(), listing_id="abc")

    assert closed == missing == invalid


def test_no_recruiter_details_are_selected_or_returned(monkeypatch):
    selected = get_open_listing.OPEN_LISTING.split("FROM job_listings", 1)[0]
    for column in ("recruiter_id", "email", "full_name", "jl.status", "applications", "count("):
        assert column not in selected

    leaky = {**LISTING_ROW, "recruiter_id": USER_ID, "email": "recruiter@example.com", "status": "open"}
    _, body = call(monkeypatch, database_with(row=leaky))
    assert set(json.loads(body)["listing"]) == {*LISTING_ROW, "skills", "application"}


def test_nothing_is_logged(monkeypatch, capsys):
    call(monkeypatch, database_with())
    call(monkeypatch, database_with(row=None))
    call(monkeypatch, database_with(), listing_id="abc")
    assert capsys.readouterr().out == ""


def test_a_recruiter_cannot_read_a_candidate_listing(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, group="recruiter")
    assert status == 403 and database.queries == []


RESUME_ROW = {"resume_id": 331, "file_name": "Nurul_Aina_Resume_v3.pdf", "assessed_at": "2026-11-17T08:12:00Z"}
RESUME = {"file_name": "Nurul_Aina_Resume_v3.pdf", "assessed_at": "2026-11-17T08:12:00Z"}
INVALID_MATCH = {"message": "Check the request and try again."}
SCORED_SKILL_ROWS = [
    {"name": "AWS", "evidenced": False},
    {"name": "Agile", "evidenced": True},
    {"name": "Docker", "evidenced": True},
    {"name": "FastAPI", "evidenced": False},
    {"name": "Git", "evidenced": True},
    {"name": "Python", "evidenced": True},
    {"name": "SQL", "evidenced": True},
    {"name": "Unit testing", "evidenced": False},
]


def scored_database(scored_skills=SCORED_SKILL_ROWS):
    return database_with(resume=RESUME_ROW, scored_skills=scored_skills)


def test_match_splits_the_listings_skills_for_the_latest_assessed_resume(monkeypatch):
    status, body = call(monkeypatch, scored_database(), query={"match": "true"})
    body = json.loads(body)

    assert status == 200
    assert body["resume"] == RESUME
    listing = body["listing"]
    assert listing["skills"] == [row["name"] for row in SCORED_SKILL_ROWS]
    assert listing["evidenced_skills"] == ["Agile", "Docker", "Git", "Python", "SQL"]
    assert listing["not_evidenced_skills"] == ["AWS", "FastAPI", "Unit testing"]
    assert listing["match"] == {"percent": 63, "evidenced_count": 5, "required_count": 8}


def test_scoring_reads_the_listing_the_resume_and_the_scored_skills(monkeypatch):
    database = scored_database()
    call(monkeypatch, database, query={"match": "true"})

    assert database.queries == [
        (get_open_listing.OPEN_LISTING, {"listing_id": 12, "user_id": USER_ID}),
        (match_scores.LATEST_ASSESSED_RESUME, {"user_id": USER_ID}),
        (get_open_listing.SCORED_LISTING_SKILLS, {"listing_id": 12, "resume_id": 331}),
    ]


def test_every_skill_evidenced_gives_100_and_an_empty_not_evidenced_group(monkeypatch):
    rows = [{"name": name, "evidenced": True} for name in ("Git", "Python", "SQL")]
    _, body = call(monkeypatch, scored_database(rows), query={"match": "true"})
    listing = json.loads(body)["listing"]

    assert listing["match"] == {"percent": 100, "evidenced_count": 3, "required_count": 3}
    assert listing["not_evidenced_skills"] == []


def test_no_skill_evidenced_gives_0(monkeypatch):
    rows = [{"name": name, "evidenced": False} for name in ("Git", "Python")]
    _, body = call(monkeypatch, scored_database(rows), query={"match": "true"})
    listing = json.loads(body)["listing"]

    assert listing["match"] == {"percent": 0, "evidenced_count": 0, "required_count": 2}
    assert listing["evidenced_skills"] == []


def test_a_listing_without_skills_scores_zero_without_failing(monkeypatch):
    status, body = call(monkeypatch, scored_database([]), query={"match": "true"})
    assert status == 200
    assert json.loads(body)["listing"]["match"] == {"percent": 0, "evidenced_count": 0, "required_count": 0}


def test_without_match_the_resume_is_returned_and_the_skills_stay_plain(monkeypatch):
    database = database_with(resume=RESUME_ROW)
    status, body = call(monkeypatch, database)
    body = json.loads(body)

    assert status == 200
    assert body == {
        "listing": {**LISTING_ROW, "skills": ["AWS", "Docker", "Python"], "application": None},
        "resume": RESUME,
    }


def test_without_an_assessed_resume_match_gives_no_score(monkeypatch):
    database = database_with()
    status, body = call(monkeypatch, database, query={"match": "true"})
    body = json.loads(body)

    assert status == 200 and body["resume"] is None
    assert set(body["listing"]) == {*LISTING_ROW, "skills", "application"}
    assert get_open_listing.SCORED_LISTING_SKILLS not in [sql for sql, _ in database.queries]


def test_only_the_signed_in_candidates_resume_is_used(monkeypatch):
    database = scored_database()
    call(monkeypatch, database, query={"match": "true", "resume_id": "999"})

    assert database.queries[1] == (match_scores.LATEST_ASSESSED_RESUME, {"user_id": USER_ID})
    assert database.queries[2][1]["resume_id"] == 331


def test_the_split_uses_the_listings_own_skills_and_every_match_method():
    sql = get_open_listing.SCORED_LISTING_SKILLS
    assert "FROM listing_skills ls" in sql
    assert "WHERE ls.listing_id = :listing_id" in sql
    assert "LEFT JOIN resume_skills rs ON rs.resume_id = :resume_id AND rs.skill_id = ls.skill_id" in sql
    assert "ORDER BY s.name" in sql
    for other in ("role_skills", "match_results", "match_method", "evidence_excerpt"):
        assert other not in sql


def test_a_closed_listing_gives_404_before_the_resume_is_looked_up(monkeypatch):
    database = database_with(row=None, resume=RESUME_ROW)
    status, body = call(monkeypatch, database, query={"match": "true"})

    assert status == 404 and json.loads(body) == NO_LONGER_AVAILABLE
    assert [sql for sql, _ in database.queries] == [get_open_listing.OPEN_LISTING]


@pytest.mark.parametrize("match", ["false", "", "TRUE", "1", "on", "true,true"])
def test_an_invalid_match_gives_400_without_a_query(monkeypatch, match):
    database = scored_database()
    status, body = call(monkeypatch, database, query={"match": match})

    assert status == 400 and json.loads(body) == INVALID_MATCH
    assert database.queries == []


def test_an_invalid_id_with_an_invalid_match_gives_404(monkeypatch):
    status, body = call(monkeypatch, scored_database(), listing_id="abc", query={"match": "nope"})
    assert status == 404 and json.loads(body) == NO_LONGER_AVAILABLE


def test_no_resume_id_text_or_evidence_is_returned(monkeypatch):
    leaky_resume = {**RESUME_ROW, "extracted_text": "Built APIs"}
    leaky_skills = [{**row, "evidence_excerpt": "Built APIs", "match_method": "lexical"} for row in SCORED_SKILL_ROWS]
    _, body = call(monkeypatch, database_with(resume=leaky_resume, scored_skills=leaky_skills), query={"match": "true"})

    assert "331" not in body and "Built APIs" not in body and "lexical" not in body
    assert json.loads(body)["resume"] == RESUME


def test_scoring_logs_nothing(monkeypatch, capsys):
    call(monkeypatch, scored_database(), query={"match": "true"})
    call(monkeypatch, database_with(), query={"match": "true"})
    call(monkeypatch, scored_database(), query={"match": "yes"})
    assert capsys.readouterr().out == ""


def test_a_recruiter_cannot_ask_for_a_match_score(monkeypatch):
    database = scored_database()
    status, _ = call(monkeypatch, database, group="recruiter", query={"match": "true"})
    assert status == 403 and database.queries == []


APPLICATION_JOIN = "LEFT JOIN applications a ON a.listing_id = jl.listing_id AND a.candidate_id = CAST(:user_id AS uuid)"
APPLIED = {"application_status": "submitted", "applied_at": "2026-12-04T03:15:00Z"}


def test_the_application_join_only_reads_the_callers_own_application():
    sql = get_open_listing.OPEN_LISTING
    selected = sql.split("FROM job_listings", 1)[0]
    assert APPLICATION_JOIN in sql
    assert "a.status AS application_status" in selected
    for column in ("application_id", "a.resume_id", "a.candidate_id,", "decision_reason"):
        assert column not in selected


def test_the_callers_application_comes_with_the_listing(monkeypatch):
    status, body = call(monkeypatch, database_with(row={**LISTING_ROW, **APPLIED}))

    assert status == 200
    assert json.loads(body)["listing"]["application"] == {"applied_at": "2026-12-04T03:15:00Z", "status": "submitted"}


def test_a_listing_the_caller_has_not_applied_to_has_a_null_application(monkeypatch):
    row = {**LISTING_ROW, "application_status": None, "applied_at": None}
    _, body = call(monkeypatch, database_with(row=row))
    assert json.loads(body)["listing"]["application"] is None


def test_the_application_is_looked_up_for_the_signed_in_candidate_only(monkeypatch):
    database = scored_database()
    call(monkeypatch, database, query={"match": "true", "user_id": "22222222-2222-2222-2222-222222222222"})

    assert database.queries[0] == (get_open_listing.OPEN_LISTING, {"listing_id": 12, "user_id": USER_ID})
    assert len(database.queries) == 3


def test_no_application_or_resume_ids_are_returned(monkeypatch):
    row = {**LISTING_ROW, **APPLIED, "application_id": 41, "resume_id": 331, "candidate_id": USER_ID}
    _, body = call(monkeypatch, database_with(row=row))
    listing = json.loads(body)["listing"]

    assert set(listing) == {*LISTING_ROW, "skills", "application"}
    assert set(listing["application"]) == {"applied_at", "status"}

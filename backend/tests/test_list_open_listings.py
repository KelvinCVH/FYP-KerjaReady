import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function
from kerjaready_shared import match_scores

list_open_listings = load_function("list-open-listings")
ROUTE = "GET /candidate/listings"
INVALID_ROLE = {"message": "Choose a role from the list."}
INVALID_LOCATION = {"message": "Choose a location from the list."}

ROWS = [
    {
        "listing_id": 12,
        "title": "Junior Backend Developer",
        "company_name": "Nexa Logistics Sdn Bhd",
        "role_title": "Backend Developer",
        "location": "Selangor",
        "employment_type": "full_time",
        "posted_at": "2026-12-02T06:46:38Z",
    },
    {
        "listing_id": 15,
        "title": "Backend Developer Intern",
        "company_name": "Kopi Cloud Sdn Bhd",
        "role_title": "Backend Developer",
        "location": "Kuala Lumpur",
        "employment_type": "internship",
        "posted_at": "2026-11-29T03:10:00Z",
    },
    {
        "listing_id": 8,
        "title": "Backend Engineer",
        "company_name": "Ladang Digital Sdn Bhd",
        "role_title": "Backend Developer",
        "location": "Remote",
        "employment_type": "contract",
        "posted_at": "2026-11-18T01:00:00Z",
    },
]
LISTINGS = [{**row, "application": None} for row in ROWS]


def database_with(rows=ROWS, resume=None, scored_rows=None):
    def answer(sql, params):
        if sql == match_scores.LATEST_ASSESSED_RESUME:
            return [resume] if resume else []
        if sql == list_open_listings.OPEN_LISTINGS:
            return rows
        if sql == list_open_listings.SCORED_OPEN_LISTINGS:
            return scored_rows if scored_rows is not None else []
        raise AssertionError(f"Unexpected query: {sql}")
    return FakeDatabase(answer)


def event(query=None, group="candidate"):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    result = {"routeKey": ROUTE, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}
    if query is not None:
        result["queryStringParameters"] = query
    return result


def call(monkeypatch, database, query=None, group="candidate"):
    monkeypatch.setattr(list_open_listings, "run_query", database)
    monkeypatch.setattr(list_open_listings.match_scores, "run_query", database)
    response = list_open_listings.handler(event(query, group), None)
    return response["statusCode"], json.loads(response["body"])


def select_list(sql):
    return sql.split("FROM job_listings", 1)[0]


def listings_query(database):
    return database.queries[-1]


LOOKUP = (match_scores.LATEST_ASSESSED_RESUME, {"user_id": USER_ID})


def test_listings_come_back_in_the_query_order_with_every_field(monkeypatch):
    status, body = call(monkeypatch, database_with())

    assert status == 200
    assert body == {"listings": LISTINGS, "resume": None}


def test_only_open_listings_are_read_newest_first():
    sql = list_open_listings.OPEN_LISTINGS
    assert "WHERE jl.status = 'open'" in sql
    assert "ORDER BY jl.created_at DESC, jl.listing_id DESC" in sql
    assert "to_char(jl.created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS\"Z\"') AS posted_at" in sql


def test_the_company_comes_from_the_recruiters_user_row_and_the_role_from_roles():
    sql = list_open_listings.OPEN_LISTINGS
    assert "JOIN users u ON u.user_id = jl.recruiter_id" in sql
    assert "u.company_name" in select_list(sql)
    assert "JOIN roles r ON r.role_id = jl.role_id" in sql


@pytest.mark.parametrize("query", [None, {}])
def test_without_filters_both_are_sent_as_null_in_one_listings_query(monkeypatch, query):
    database = database_with()
    call(monkeypatch, database, query)

    assert database.queries == [LOOKUP, (list_open_listings.OPEN_LISTINGS, {"role_id": None, "location": None, "user_id": USER_ID})]


def test_the_role_filter_alone(monkeypatch):
    database = database_with()
    call(monkeypatch, database, {"role_id": "4"})

    assert listings_query(database)[1] == {"role_id": 4, "location": None, "user_id": USER_ID}
    assert "(CAST(:role_id AS bigint) IS NULL OR jl.role_id = CAST(:role_id AS bigint))" in listings_query(database)[0]


def test_the_location_filter_alone(monkeypatch):
    database = database_with()
    call(monkeypatch, database, {"location": "Kuala Lumpur"})

    assert listings_query(database)[1] == {"role_id": None, "location": "Kuala Lumpur", "user_id": USER_ID}
    assert "(CAST(:location AS text) IS NULL OR jl.location = CAST(:location AS text))" in listings_query(database)[0]


def test_both_filters_together(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, {"role_id": "4", "location": "Remote"})

    assert status == 200
    assert database.queries == [LOOKUP, (list_open_listings.OPEN_LISTINGS, {"role_id": 4, "location": "Remote", "user_id": USER_ID})]


def test_the_filters_are_sent_as_typed_parameters(monkeypatch):
    sent = []
    monkeypatch.setattr(list_open_listings, "run_query", lambda sql, parameters: sent.append(parameters) or [])
    monkeypatch.setattr(list_open_listings.match_scores, "run_query", lambda sql, parameters: [])
    list_open_listings.handler(event({"role_id": "4", "location": "Penang"}), None)
    list_open_listings.handler(event(), None)

    assert sent[0] == [
        {"name": "role_id", "value": {"longValue": 4}},
        {"name": "location", "value": {"stringValue": "Penang"}},
        {"name": "user_id", "value": {"stringValue": USER_ID}},
    ]
    assert sent[1] == [
        {"name": "role_id", "value": {"isNull": True}},
        {"name": "location", "value": {"isNull": True}},
        {"name": "user_id", "value": {"stringValue": USER_ID}},
    ]


@pytest.mark.parametrize("role_id", ["abc", "0", "-3", "1.5", "", "²", "007", "1" * 19, " 4"])
def test_an_invalid_role_gives_400_without_a_query(monkeypatch, role_id):
    database = database_with()
    status, body = call(monkeypatch, database, {"role_id": role_id})

    assert status == 400 and body == INVALID_ROLE
    assert database.queries == []


@pytest.mark.parametrize("location", ["Mars", "selangor", "", "Kuala%20Lumpur", "Kuala+Lumpur", " Selangor"])
def test_a_location_outside_the_list_gives_400_without_a_query(monkeypatch, location):
    database = database_with()
    status, body = call(monkeypatch, database, {"location": location})

    assert status == 400 and body == INVALID_LOCATION
    assert database.queries == []


def test_the_role_is_checked_before_the_location(monkeypatch):
    status, body = call(monkeypatch, database_with(), {"role_id": "abc", "location": "Mars"})
    assert status == 400 and body == INVALID_ROLE


def test_an_unknown_role_gives_an_empty_list(monkeypatch):
    status, body = call(monkeypatch, database_with(rows=[]), {"role_id": "999"})
    assert status == 200 and body == {"listings": [], "resume": None}


def test_the_largest_role_id_is_accepted(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, {"role_id": "9" * 18})
    assert status == 200 and listings_query(database)[1]["role_id"] == 999999999999999999


def test_no_recruiter_details_are_selected_or_returned(monkeypatch):
    selected = select_list(list_open_listings.OPEN_LISTINGS)
    for column in ("recruiter_id", "email", "full_name", "jl.status", "applications", "count("):
        assert column not in selected

    leaky = [{**row, "recruiter_id": USER_ID, "email": "recruiter@example.com", "applicant_count": 3} for row in ROWS]
    _, body = call(monkeypatch, database_with(rows=leaky))
    assert all(set(listing) == {*ROWS[0], "application"} for listing in body["listings"])


def test_nothing_is_logged(monkeypatch, capsys):
    call(monkeypatch, database_with(), {"role_id": "4", "location": "Selangor"})
    call(monkeypatch, database_with(), {"role_id": "abc"})
    assert capsys.readouterr().out == ""


def test_a_recruiter_cannot_browse_candidate_listings(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, group="recruiter")
    assert status == 403 and database.queries == []


RESUME_ROW = {"resume_id": 331, "file_name": "Nurul_Aina_Resume_v3.pdf", "assessed_at": "2026-11-17T08:12:00Z"}
RESUME = {"file_name": "Nurul_Aina_Resume_v3.pdf", "assessed_at": "2026-11-17T08:12:00Z"}
COUNTS = [(10, 14), (5, 6), (0, 8)]
SCORED_ROWS = [
    {**row, "evidenced_count": evidenced, "required_count": required}
    for row, (evidenced, required) in zip(ROWS, COUNTS)
]
INVALID_MATCH = {"message": "Check the request and try again."}


def scored_database(scored_rows=SCORED_ROWS):
    return database_with(resume=RESUME_ROW, scored_rows=scored_rows)


def test_match_scores_come_with_each_listing_for_the_latest_assessed_resume(monkeypatch):
    status, body = call(monkeypatch, scored_database(), {"match": "true"})

    assert status == 200
    assert body["resume"] == RESUME
    assert [listing["match"] for listing in body["listings"]] == [
        {"percent": 71, "evidenced_count": 10, "required_count": 14},
        {"percent": 83, "evidenced_count": 5, "required_count": 6},
        {"percent": 0, "evidenced_count": 0, "required_count": 8},
    ]
    assert [listing["listing_id"] for listing in body["listings"]] == [12, 15, 8]
    assert all(set(listing) == {*ROWS[0], "application", "match"} for listing in body["listings"])


def test_scoring_takes_two_queries_whatever_the_number_of_listings(monkeypatch):
    many = [{**SCORED_ROWS[0], "listing_id": number} for number in range(1, 41)]
    database = scored_database(many)
    status, body = call(monkeypatch, database, {"match": "true", "role_id": "4", "location": "Selangor"})

    assert status == 200 and len(body["listings"]) == 40
    assert database.queries == [
        LOOKUP,
        (list_open_listings.SCORED_OPEN_LISTINGS, {"role_id": 4, "location": "Selangor", "user_id": USER_ID, "resume_id": 331}),
    ]


def test_without_match_the_resume_is_still_returned_but_no_score(monkeypatch):
    database = database_with(resume=RESUME_ROW)
    status, body = call(monkeypatch, database)

    assert status == 200
    assert body == {"listings": LISTINGS, "resume": RESUME}
    assert [sql for sql, _ in database.queries] == [match_scores.LATEST_ASSESSED_RESUME, list_open_listings.OPEN_LISTINGS]


def test_without_an_assessed_resume_match_gives_no_score(monkeypatch):
    database = database_with()
    status, body = call(monkeypatch, database, {"match": "true"})

    assert status == 200
    assert body == {"listings": LISTINGS, "resume": None}
    assert all("match" not in listing for listing in body["listings"])
    assert [sql for sql, _ in database.queries] == [match_scores.LATEST_ASSESSED_RESUME, list_open_listings.OPEN_LISTINGS]


def test_only_the_signed_in_candidates_resume_is_used(monkeypatch):
    database = scored_database()
    call(monkeypatch, database, {"match": "true", "resume_id": "999", "user_id": "someone-else"})

    assert database.queries[0] == LOOKUP
    assert listings_query(database)[1]["resume_id"] == 331


def test_the_score_uses_the_listings_own_skills_not_the_role_profile():
    sql = list_open_listings.SCORED_OPEN_LISTINGS
    assert "FROM listing_skills ls" in sql
    assert "WHERE ls.listing_id = jl.listing_id" in sql
    assert "LEFT JOIN resume_skills rs ON rs.resume_id = :resume_id AND rs.skill_id = ls.skill_id" in sql
    for other in ("role_skills", "match_results", "job_postings"):
        assert other not in sql


def test_every_match_method_counts_as_evidenced():
    sql = list_open_listings.SCORED_OPEN_LISTINGS
    assert "count(rs.skill_id) AS evidenced_count" in sql
    assert "match_method" not in sql


def test_the_scored_query_keeps_the_filters_and_the_newest_first_order():
    plain = list_open_listings.OPEN_LISTINGS
    scored = list_open_listings.SCORED_OPEN_LISTINGS
    assert plain.split("WHERE jl.status", 1)[1] == scored.split("WHERE jl.status", 1)[1]
    assert select_list(plain).strip() in select_list(scored)


@pytest.mark.parametrize("match", ["false", "", "TRUE", "1", "on", "true,true", " true"])
def test_an_invalid_match_gives_400_without_a_query(monkeypatch, match):
    database = scored_database()
    status, body = call(monkeypatch, database, {"match": match})

    assert status == 400 and body == INVALID_MATCH
    assert database.queries == []


def test_no_resume_id_text_or_evidence_is_returned(monkeypatch):
    leaky_resume = {**RESUME_ROW, "extracted_text": "Built APIs", "evidence_excerpt": "Built APIs"}
    database = database_with(resume=leaky_resume, scored_rows=SCORED_ROWS)
    _, body = call(monkeypatch, database, {"match": "true"})

    assert body["resume"] == RESUME
    for listing in body["listings"]:
        assert "resume_id" not in listing and "evidenced_count" not in listing


def test_scoring_logs_nothing(monkeypatch, capsys):
    call(monkeypatch, scored_database(), {"match": "true"})
    call(monkeypatch, database_with(), {"match": "true"})
    call(monkeypatch, scored_database(), {"match": "yes"})
    assert capsys.readouterr().out == ""


def test_a_recruiter_cannot_ask_for_match_scores(monkeypatch):
    database = scored_database()
    status, _ = call(monkeypatch, database, {"match": "true"}, group="recruiter")
    assert status == 403 and database.queries == []


APPLICATION_JOIN = "LEFT JOIN applications a ON a.listing_id = jl.listing_id AND a.candidate_id = CAST(:user_id AS uuid)"
APPLIED_ROW = {**ROWS[0], "application_status": "submitted", "applied_at": "2026-12-04T03:15:00Z"}
NOT_APPLIED_ROWS = [{**row, "application_status": None, "applied_at": None} for row in ROWS[1:]]


@pytest.mark.parametrize("sql", [list_open_listings.OPEN_LISTINGS, list_open_listings.SCORED_OPEN_LISTINGS])
def test_the_application_join_only_reads_the_callers_own_application(sql):
    assert APPLICATION_JOIN in sql
    assert "a.status AS application_status" in select_list(sql)
    assert "AS applied_at" in select_list(sql)
    for column in ("application_id", "a.resume_id", "a.candidate_id,", "decision_reason"):
        assert column not in select_list(sql)


def test_each_listing_carries_the_callers_application_or_null(monkeypatch):
    status, body = call(monkeypatch, database_with(rows=[APPLIED_ROW, *NOT_APPLIED_ROWS]))

    assert status == 200
    assert [listing["application"] for listing in body["listings"]] == [
        {"applied_at": "2026-12-04T03:15:00Z", "status": "submitted"},
        None,
        None,
    ]


def test_scored_listings_carry_the_application_too(monkeypatch):
    scored = [{**APPLIED_ROW, "evidenced_count": 10, "required_count": 14}]
    database = scored_database(scored)
    status, body = call(monkeypatch, database, {"match": "true"})

    assert status == 200
    assert body["listings"][0]["application"] == {"applied_at": "2026-12-04T03:15:00Z", "status": "submitted"}
    assert body["listings"][0]["match"]["percent"] == 71
    assert len(database.queries) == 2


def test_the_application_is_looked_up_for_the_signed_in_candidate_only(monkeypatch):
    database = database_with()
    call(monkeypatch, database, {"user_id": "22222222-2222-2222-2222-222222222222"})

    assert listings_query(database)[1]["user_id"] == USER_ID


def test_no_application_or_resume_ids_are_returned(monkeypatch):
    leaky = [{**APPLIED_ROW, "application_id": 41, "resume_id": 331, "candidate_id": USER_ID}]
    _, body = call(monkeypatch, database_with(rows=leaky))

    [listing] = body["listings"]
    assert set(listing) == {*ROWS[0], "application"}
    assert set(listing["application"]) == {"applied_at", "status"}

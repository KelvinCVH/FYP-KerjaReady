import json

from conftest import USER_ID, FakeDatabase, load_function

list_listings = load_function("list-listings")
ROUTE = "GET /recruiter/listings"

ROWS = [
    {
        "listing_id": 9,
        "title": "Junior Backend Developer",
        "role_title": "Backend Developer",
        "location": "Selangor",
        "employment_type": "full_time",
        "status": "open",
        "posted_at": "2026-12-02T06:46:38Z",
        "applicant_count": 0,
        "description": "We are looking for a Junior Backend Developer.",
    },
    {
        "listing_id": 4,
        "title": "QA Engineer",
        "role_title": "QA / Software Tester",
        "location": "Penang",
        "employment_type": "contract",
        "status": "closed",
        "posted_at": "2026-11-03T02:00:00Z",
        "applicant_count": 4,
        "description": "Test our booking platform.",
    },
    {
        "listing_id": 7,
        "title": "Data Analyst Intern",
        "role_title": "Data Analyst",
        "location": "Kuala Lumpur",
        "employment_type": "internship",
        "status": "open",
        "posted_at": "2026-11-28T09:30:00Z",
        "applicant_count": 6,
        "description": "Analyse delivery data.",
    },
]

SKILL_ROWS = [
    {"listing_id": 9, "name": "AWS"},
    {"listing_id": 4, "name": "Cypress"},
    {"listing_id": 9, "name": "Docker"},
    {"listing_id": 9, "name": "Python"},
    {"listing_id": 4, "name": "Selenium"},
]


def database_with(rows=ROWS, skill_rows=SKILL_ROWS):
    def answer(sql, params):
        if sql == list_listings.LISTINGS:
            return rows
        if sql == list_listings.LISTING_SKILLS:
            return skill_rows
        raise AssertionError(f"Unexpected query: {sql}")
    return FakeDatabase(answer)


def event(group="recruiter"):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    return {"routeKey": ROUTE, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}


def call(monkeypatch, database, group="recruiter"):
    monkeypatch.setattr(list_listings, "run_query", database)
    response = list_listings.handler(event(group), None)
    return response["statusCode"], json.loads(response["body"])


def test_listings_come_in_the_query_order_with_every_field(monkeypatch):
    status, body = call(monkeypatch, database_with())

    assert status == 200
    assert [listing["listing_id"] for listing in body["listings"]] == [9, 4, 7]
    assert body["listings"][0] == {**ROWS[0], "skills": ["AWS", "Docker", "Python"]}
    assert body["listings"][1]["applicant_count"] == 4 and body["listings"][1]["status"] == "closed"


def test_the_newest_listing_comes_first(monkeypatch):
    database = database_with()
    call(monkeypatch, database)
    sql = database.queries[0][0]
    assert "ORDER BY jl.created_at DESC, jl.listing_id DESC" in sql
    assert "to_char(jl.created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS\"Z\"') AS posted_at" in sql


def test_each_listing_gets_its_own_skills_in_alphabetical_order(monkeypatch):
    _, body = call(monkeypatch, database_with())
    skills = {listing["listing_id"]: listing["skills"] for listing in body["listings"]}

    assert skills == {9: ["AWS", "Docker", "Python"], 4: ["Cypress", "Selenium"], 7: []}
    assert "ORDER BY s.name" in list_listings.LISTING_SKILLS


def test_applicants_are_counted_from_applications():
    assert "(SELECT count(*) FROM applications a WHERE a.listing_id = jl.listing_id) AS applicant_count" in (
        list_listings.LISTINGS
    )


def test_only_the_recruiters_own_listings_are_read_with_two_queries(monkeypatch):
    database = database_with()
    call(monkeypatch, database)

    assert [sql for sql, _ in database.queries] == [list_listings.LISTINGS, list_listings.LISTING_SKILLS]
    assert all(params == {"user_id": USER_ID} for _, params in database.queries)
    assert all("recruiter_id = CAST(:user_id AS uuid)" in sql for sql, _ in database.queries)


def test_a_recruiter_with_no_listings_gets_an_empty_list_from_one_query(monkeypatch):
    database = database_with(rows=[])
    status, body = call(monkeypatch, database)

    assert status == 200 and body == {"listings": []}
    assert [sql for sql, _ in database.queries] == [list_listings.LISTINGS]


def test_nothing_is_logged(monkeypatch, capsys):
    call(monkeypatch, database_with())
    assert capsys.readouterr().out == ""


def test_a_candidate_cannot_list_listings(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, group="candidate")
    assert status == 403 and database.queries == []

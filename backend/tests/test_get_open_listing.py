import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function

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


def database_with(row=LISTING_ROW, skills=SKILL_ROWS):
    def answer(sql, params):
        if sql == get_open_listing.OPEN_LISTING:
            return [row] if row and params["listing_id"] == row["listing_id"] else []
        if sql == get_open_listing.LISTING_SKILLS:
            return skills
        raise AssertionError(f"Unexpected query: {sql}")
    return FakeDatabase(answer)


def event(listing_id="12", group="candidate", path=True):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    result = {"routeKey": ROUTE, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}
    if path:
        result["pathParameters"] = {"listing_id": listing_id}
    return result


def call(monkeypatch, database, **options):
    monkeypatch.setattr(get_open_listing, "run_query", database)
    response = get_open_listing.handler(event(**options), None)
    return response["statusCode"], response["body"]


def test_the_listing_comes_back_with_its_fields_and_skills(monkeypatch):
    status, body = call(monkeypatch, database_with())

    assert status == 200
    assert json.loads(body) == {"listing": {**LISTING_ROW, "skills": ["AWS", "Docker", "Python"]}}


def test_skills_are_read_in_alphabetical_order_for_this_listing(monkeypatch):
    database = database_with()
    call(monkeypatch, database)

    assert [sql for sql, _ in database.queries] == [get_open_listing.OPEN_LISTING, get_open_listing.LISTING_SKILLS]
    assert all(params == {"listing_id": 12} for _, params in database.queries)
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
    for column in ("recruiter_id", "email", "full_name", "status", "applications", "count("):
        assert column not in selected

    leaky = {**LISTING_ROW, "recruiter_id": USER_ID, "email": "recruiter@example.com", "status": "open"}
    _, body = call(monkeypatch, database_with(row=leaky))
    assert set(json.loads(body)["listing"]) == {*LISTING_ROW, "skills"}


def test_nothing_is_logged(monkeypatch, capsys):
    call(monkeypatch, database_with())
    call(monkeypatch, database_with(row=None))
    call(monkeypatch, database_with(), listing_id="abc")
    assert capsys.readouterr().out == ""


def test_a_recruiter_cannot_read_a_candidate_listing(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, group="recruiter")
    assert status == 403 and database.queries == []

import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function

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


def database_with(rows=ROWS):
    def answer(sql, params):
        if sql == list_open_listings.OPEN_LISTINGS:
            return rows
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
    response = list_open_listings.handler(event(query, group), None)
    return response["statusCode"], json.loads(response["body"])


def select_list(sql):
    return sql.split("FROM job_listings", 1)[0]


def test_listings_come_back_in_the_query_order_with_every_field(monkeypatch):
    status, body = call(monkeypatch, database_with())

    assert status == 200
    assert body == {"listings": ROWS}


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
def test_without_filters_both_are_sent_as_null_in_one_query(monkeypatch, query):
    database = database_with()
    call(monkeypatch, database, query)

    assert database.queries == [(list_open_listings.OPEN_LISTINGS, {"role_id": None, "location": None})]


def test_the_role_filter_alone(monkeypatch):
    database = database_with()
    call(monkeypatch, database, {"role_id": "4"})

    assert database.queries[0][1] == {"role_id": 4, "location": None}
    assert "(CAST(:role_id AS bigint) IS NULL OR jl.role_id = CAST(:role_id AS bigint))" in database.queries[0][0]


def test_the_location_filter_alone(monkeypatch):
    database = database_with()
    call(monkeypatch, database, {"location": "Kuala Lumpur"})

    assert database.queries[0][1] == {"role_id": None, "location": "Kuala Lumpur"}
    assert "(CAST(:location AS text) IS NULL OR jl.location = CAST(:location AS text))" in database.queries[0][0]


def test_both_filters_together(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, {"role_id": "4", "location": "Remote"})

    assert status == 200
    assert database.queries == [(list_open_listings.OPEN_LISTINGS, {"role_id": 4, "location": "Remote"})]


def test_the_filters_are_sent_as_typed_parameters(monkeypatch):
    sent = []
    monkeypatch.setattr(list_open_listings, "run_query", lambda sql, parameters: sent.append(parameters) or [])
    list_open_listings.handler(event({"role_id": "4", "location": "Penang"}), None)
    list_open_listings.handler(event(), None)

    assert sent[0] == [
        {"name": "role_id", "value": {"longValue": 4}},
        {"name": "location", "value": {"stringValue": "Penang"}},
    ]
    assert sent[1] == [
        {"name": "role_id", "value": {"isNull": True}},
        {"name": "location", "value": {"isNull": True}},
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
    assert status == 200 and body == {"listings": []}


def test_the_largest_role_id_is_accepted(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, {"role_id": "9" * 18})
    assert status == 200 and database.queries[0][1]["role_id"] == 999999999999999999


def test_no_recruiter_details_are_selected_or_returned(monkeypatch):
    selected = select_list(list_open_listings.OPEN_LISTINGS)
    for column in ("recruiter_id", "email", "full_name", "status", "applications", "count("):
        assert column not in selected

    leaky = [{**row, "recruiter_id": USER_ID, "email": "recruiter@example.com", "applicant_count": 3} for row in ROWS]
    _, body = call(monkeypatch, database_with(rows=leaky))
    assert all(set(listing) == set(ROWS[0]) for listing in body["listings"])


def test_nothing_is_logged(monkeypatch, capsys):
    call(monkeypatch, database_with(), {"role_id": "4", "location": "Selangor"})
    call(monkeypatch, database_with(), {"role_id": "abc"})
    assert capsys.readouterr().out == ""


def test_a_recruiter_cannot_browse_candidate_listings(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, group="recruiter")
    assert status == 403 and database.queries == []

import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function

close_listing = load_function("close-listing")
ROUTE = "POST /recruiter/listings/{listing_id}/close"
NOT_FOUND = {"message": "We couldn't find this listing."}


def database_with(owned=(12,)):
    def answer(sql, params):
        if sql == close_listing.CLOSE_LISTING:
            return [{"listing_id": params["listing_id"]}] if params["listing_id"] in owned else []
        raise AssertionError(f"Unexpected query: {sql}")
    return FakeDatabase(answer)


def event(listing_id="12", group="recruiter"):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    return {
        "routeKey": ROUTE,
        "pathParameters": {"listing_id": listing_id},
        "requestContext": {"authorizer": {"jwt": {"claims": claims}}},
    }


def call(monkeypatch, database, **options):
    monkeypatch.setattr(close_listing, "run_query", database)
    response = close_listing.handler(event(**options), None)
    return response["statusCode"], json.loads(response["body"])


def test_closing_sets_the_listing_to_closed(monkeypatch):
    database = database_with()
    status, body = call(monkeypatch, database)

    assert status == 200 and body == {"listing_id": 12, "status": "closed"}
    assert database.queries == [(close_listing.CLOSE_LISTING, {"listing_id": 12, "user_id": USER_ID})]


def test_closing_again_gives_the_same_answer(monkeypatch):
    database = database_with()
    first = call(monkeypatch, database)
    second = call(monkeypatch, database)
    assert first == second == (200, {"listing_id": 12, "status": "closed"})


def test_the_statement_only_closes_the_recruiters_own_listing_and_keeps_applications():
    sql = close_listing.CLOSE_LISTING
    assert "UPDATE job_listings SET status = 'closed'" in sql
    assert "WHERE listing_id = :listing_id AND recruiter_id = CAST(:user_id AS uuid)" in sql
    assert "DELETE" not in sql.upper()
    assert "applications" not in sql


def test_another_recruiters_listing_or_a_missing_one_gives_404(monkeypatch):
    status, body = call(monkeypatch, database_with(owned=()))
    assert status == 404 and body == NOT_FOUND


@pytest.mark.parametrize("listing_id", ["abc", "0", "-3", "1.5", "", "²", "1" * 19, None])
def test_an_invalid_id_gives_404_without_a_query(monkeypatch, listing_id):
    database = database_with()
    status, body = call(monkeypatch, database, listing_id=listing_id)
    assert status == 404 and body == NOT_FOUND and database.queries == []


def test_nothing_is_logged(monkeypatch, capsys):
    call(monkeypatch, database_with())
    call(monkeypatch, database_with(owned=()))
    assert capsys.readouterr().out == ""


def test_a_candidate_cannot_close_a_listing(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, group="candidate")
    assert status == 403 and database.queries == []

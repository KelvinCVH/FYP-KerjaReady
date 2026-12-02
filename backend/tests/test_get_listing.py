import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function

get_listing = load_function("get-listing")
ROUTE = "GET /recruiter/listings/{listing_id}"
NOT_FOUND = {"message": "We couldn't find this listing."}

DESCRIPTION = """We are looking for a Junior Backend Developer to join our product team in Petaling Jaya. \
You will build and maintain the services behind our logistics booking platform.

What you will do
Build REST APIs with Python and FastAPI.
Design and query PostgreSQL databases.
Package services with Docker and deploy them to AWS.

What we are looking for
Knowledge of Linux and Git."""

LISTING_ROW = {
    "listing_id": 12,
    "title": "Junior Backend Developer",
    "role_id": 4,
    "location": "Selangor",
    "employment_type": "full_time",
    "description": DESCRIPTION,
    "status": "open",
    "applicant_count": 0,
}

SAVED_SKILLS = [
    {"skill_id": 30, "name": "AWS"},
    {"skill_id": 31, "name": "Docker"},
    {"skill_id": 32, "name": "FastAPI"},
    {"skill_id": 33, "name": "Git"},
    {"skill_id": 34, "name": "Kubernetes"},
    {"skill_id": 35, "name": "Python"},
    {"skill_id": 36, "name": "Terraform"},
]


def database_with(row=LISTING_ROW, skills=SAVED_SKILLS):
    def answer(sql, params):
        if sql == get_listing.LISTING:
            return [row] if row and params["listing_id"] == row["listing_id"] else []
        if sql == get_listing.LISTING_SKILLS:
            return skills
        raise AssertionError(f"Unexpected query: {sql}")
    return FakeDatabase(answer)


def event(listing_id="12", group="recruiter", path=True):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    result = {"routeKey": ROUTE, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}
    if path:
        result["pathParameters"] = {"listing_id": listing_id}
    return result


def call(monkeypatch, database, **options):
    monkeypatch.setattr(get_listing, "run_query", database)
    response = get_listing.handler(event(**options), None)
    return response["statusCode"], json.loads(response["body"])


def test_the_listing_comes_back_with_its_fields(monkeypatch):
    status, body = call(monkeypatch, database_with())

    assert status == 200
    listing = body["listing"]
    assert {key: listing[key] for key in LISTING_ROW} == LISTING_ROW
    assert listing["skills_locked"] is False


def test_saved_skills_found_in_the_description_come_first_in_its_order_with_their_line(monkeypatch):
    _, body = call(monkeypatch, database_with())

    assert body["listing"]["skills"] == [
        {"skill_id": 35, "name": "Python", "line": "Build REST APIs with Python and FastAPI."},
        {"skill_id": 32, "name": "FastAPI", "line": "Build REST APIs with Python and FastAPI."},
        {"skill_id": 30, "name": "AWS", "line": "Package services with Docker and deploy them to AWS."},
        {"skill_id": 31, "name": "Docker", "line": "Package services with Docker and deploy them to AWS."},
        {"skill_id": 33, "name": "Git", "line": "Knowledge of Linux and Git."},
        {"skill_id": 34, "name": "Kubernetes", "line": None},
        {"skill_id": 36, "name": "Terraform", "line": None},
    ]


def test_skills_found_in_the_description_but_not_saved_are_left_out(monkeypatch):
    _, body = call(monkeypatch, database_with())
    names = [skill["name"] for skill in body["listing"]["skills"]]
    assert "PostgreSQL" not in names and "Linux" not in names


@pytest.mark.parametrize(("count", "locked"), [(0, False), (1, True), (11, True)])
def test_skills_are_locked_once_the_listing_has_applicants(monkeypatch, count, locked):
    _, body = call(monkeypatch, database_with(row={**LISTING_ROW, "applicant_count": count}))
    assert body["listing"]["skills_locked"] is locked
    assert body["listing"]["applicant_count"] == count


def test_a_closed_listing_is_returned_so_the_page_can_explain_it(monkeypatch):
    status, body = call(monkeypatch, database_with(row={**LISTING_ROW, "status": "closed"}))
    assert status == 200 and body["listing"]["status"] == "closed"


def test_the_listing_is_read_for_this_recruiter_only(monkeypatch):
    database = database_with()
    call(monkeypatch, database)

    assert [sql for sql, _ in database.queries] == [get_listing.LISTING, get_listing.LISTING_SKILLS]
    assert database.queries[0][1] == {"listing_id": 12, "user_id": USER_ID}
    assert "jl.recruiter_id = CAST(:user_id AS uuid)" in get_listing.LISTING
    assert database.queries[1][1] == {"listing_id": 12}


def test_another_recruiters_listing_or_a_missing_one_gives_404_without_reading_skills(monkeypatch):
    database = database_with(row=None)
    status, body = call(monkeypatch, database)

    assert status == 404 and body == NOT_FOUND
    assert [sql for sql, _ in database.queries] == [get_listing.LISTING]


@pytest.mark.parametrize("listing_id", ["abc", "0", "-3", "1.5", "", "²", "007", "1" * 19, None])
def test_an_invalid_id_gives_404_without_a_query(monkeypatch, listing_id):
    database = database_with()
    status, body = call(monkeypatch, database, listing_id=listing_id)

    assert status == 404 and body == NOT_FOUND
    assert database.queries == []


def test_no_path_parameters_gives_404_without_a_query(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, path=False)
    assert status == 404 and database.queries == []


def test_the_largest_id_is_accepted(monkeypatch):
    database = database_with(row={**LISTING_ROW, "listing_id": 999999999999999999})
    status, _ = call(monkeypatch, database, listing_id="9" * 18)
    assert status == 200


def test_nothing_is_logged(monkeypatch, capsys):
    call(monkeypatch, database_with())
    call(monkeypatch, database_with(row=None))
    assert capsys.readouterr().out == ""


def test_a_candidate_cannot_read_a_listing(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, group="candidate")
    assert status == 403 and database.queries == []

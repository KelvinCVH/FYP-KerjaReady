import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function

create_listing = load_function("create-listing")
ROUTE = "POST /recruiter/listings"
DESCRIPTION = "We are looking for a Junior Backend Developer. " * 5

ROLE_MESSAGE = {"message": "Choose the role this job belongs to."}
SKILLS_MESSAGE = {"message": "Choose skills from the KerjaReady skill list."}


def valid_body(**changes):
    body = {
        "title": "  Junior Backend Developer  ",
        "role_id": 4,
        "location": "Selangor",
        "employment_type": "full_time",
        "description": f"  {DESCRIPTION}  ",
        "skill_ids": [3, 17, 42],
    }
    body.update(changes)
    return body


def database_with(roles=(4,), skills=(3, 17, 42), listing_id=7):
    def answer(sql, params):
        if sql == create_listing.ROLE:
            return [{"role_id": params["role_id"]}] if params["role_id"] in roles else []
        if sql == create_listing.SKILLS:
            ids = [int(value) for value in params["skill_ids"].split(",")]
            return [{"skill_id": skill_id} for skill_id in ids if skill_id in skills]
        return [{"listing_id": listing_id}]
    return FakeDatabase(answer)


def event(body, group="recruiter"):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    raw = body if isinstance(body, str) else json.dumps(body)
    return {"routeKey": ROUTE, "body": raw, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}


def call(monkeypatch, database, body, group="recruiter"):
    monkeypatch.setattr(create_listing, "run_query", database)
    response = create_listing.handler(event(body, group), None)
    return response["statusCode"], json.loads(response["body"])


def writes(database):
    return [(sql, params) for sql, params in database.queries if sql == create_listing.CREATE_LISTING]


def test_a_valid_listing_is_saved_open_with_its_skills_in_one_statement(monkeypatch):
    database = database_with()
    status, body = call(monkeypatch, database, valid_body())

    assert status == 201 and body == {"listing_id": 7}
    [(sql, params)] = writes(database)
    assert params == {
        "user_id": USER_ID,
        "role_id": 4,
        "title": "Junior Backend Developer",
        "description": DESCRIPTION.strip(),
        "location": "Selangor",
        "employment_type": "full_time",
        "skill_ids": "3,17,42",
    }
    assert sql.strip().startswith("WITH listing AS (")
    assert "'open'" in sql
    assert "INSERT INTO listing_skills (listing_id, skill_id)" in sql
    assert "unnest(CAST(string_to_array(:skill_ids, ',') AS bigint[]))" in sql


def test_the_role_and_skills_are_checked_before_the_write(monkeypatch):
    database = database_with()
    call(monkeypatch, database, valid_body())

    assert [sql for sql, _ in database.queries] == [create_listing.ROLE, create_listing.SKILLS, create_listing.CREATE_LISTING]
    assert database.queries[1][1] == {"skill_ids": "3,17,42"}


def test_nothing_from_the_body_is_logged(monkeypatch, capsys):
    call(monkeypatch, database_with(), valid_body())
    call(monkeypatch, database_with(roles=()), valid_body())
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"title": ""}, "Enter a job title."),
        ({"title": "   "}, "Enter a job title."),
        ({"title": None}, "Enter a job title."),
        ({"title": 12}, "Enter a job title."),
        ({"title": "x" * 121}, "Shorten the job title to 120 characters or fewer."),
        ({"location": "Singapore"}, "Choose a location from the list."),
        ({"location": None}, "Choose a location from the list."),
        ({"location": ["Selangor"]}, "Choose a location from the list."),
        ({"employment_type": "Full-time"}, "Choose an employment type from the list."),
        ({"employment_type": ["full_time"]}, "Choose an employment type from the list."),
        ({"description": "x" * 199}, "Write at least 200 characters so skills can be detected. You have 199."),
        ({"description": "x" * 5001}, "Shorten the description to 5,000 characters or fewer. You have 5,001."),
        ({"description": None}, "Write at least 200 characters so skills can be detected. You have 0."),
        ({"skill_ids": []}, "Add at least one skill before you publish this listing."),
        ({"skill_ids": None}, "Add at least one skill before you publish this listing."),
        ({"skill_ids": "3,17"}, "Add at least one skill before you publish this listing."),
    ],
)
def test_each_rule_gives_its_message_without_a_query(monkeypatch, changes, message):
    database = database_with()
    status, body = call(monkeypatch, database, valid_body(**changes))

    assert status == 400 and body == {"message": message}
    assert database.queries == []


def test_a_title_of_exactly_120_characters_is_accepted(monkeypatch):
    status, _ = call(monkeypatch, database_with(), valid_body(title="x" * 120))
    assert status == 201


@pytest.mark.parametrize("role_id", [True, False, 1.0, 4.0, "4", 0, -1, None, [4], 2**63])
def test_a_role_id_that_is_not_a_real_positive_int_gives_400_without_a_query(monkeypatch, role_id):
    database = database_with(roles=(1, 4))
    status, body = call(monkeypatch, database, valid_body(role_id=role_id))

    assert status == 400 and body == ROLE_MESSAGE
    assert database.queries == []


def test_a_role_that_does_not_exist_gives_400_without_a_write(monkeypatch):
    database = database_with(roles=())
    status, body = call(monkeypatch, database, valid_body())

    assert status == 400 and body == ROLE_MESSAGE
    assert writes(database) == []


@pytest.mark.parametrize(
    "skill_ids",
    [[True], [False], [3, True], [1.0], [3, 17.0], ["3"], [0], [-3], [None], [[3]], [3, 3], [3, 17, 3], [2**63]],
)
def test_a_skill_id_that_is_not_a_real_unique_positive_int_gives_400_without_a_query(monkeypatch, skill_ids):
    database = database_with(skills=(1, 3, 17))
    status, body = call(monkeypatch, database, valid_body(skill_ids=skill_ids))

    assert status == 400 and body == SKILLS_MESSAGE
    assert database.queries == []


def test_a_skill_that_does_not_exist_gives_400_without_a_write(monkeypatch):
    database = database_with(skills=(3, 17))
    status, body = call(monkeypatch, database, valid_body())

    assert status == 400 and body == SKILLS_MESSAGE
    assert writes(database) == []


@pytest.mark.parametrize("body", ["not json", "[]", "null", '"text"'])
def test_a_body_that_is_not_a_json_object_gives_400(monkeypatch, body):
    database = database_with()
    status, response = call(monkeypatch, database, body)

    assert status == 400 and response == {"message": "Check the listing details and try again."}
    assert database.queries == []


@pytest.mark.parametrize(("key", "label"), [("full_time", "Full-time"), ("internship", "Internship")])
def test_every_employment_type_key_is_accepted(monkeypatch, key, label):
    status, _ = call(monkeypatch, database_with(), valid_body(employment_type=key))
    assert status == 201


def test_a_candidate_cannot_create_a_listing(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, valid_body(), group="candidate")
    assert status == 403 and database.queries == []

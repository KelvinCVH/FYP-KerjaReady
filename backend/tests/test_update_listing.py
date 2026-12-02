import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function

update_listing = load_function("update-listing")
ROUTE = "PUT /recruiter/listings/{listing_id}"
DESCRIPTION = "We are looking for a Junior Backend Developer. " * 5

NOT_FOUND = {"message": "We couldn't find this listing."}
CLOSED = {"message": "This listing is closed, so it can't be edited."}
LOCKED = {"message": "Skills are locked because candidates have applied."}
ROLE_MESSAGE = {"message": "Choose the role this job belongs to."}
SKILLS_MESSAGE = {"message": "Choose skills from the KerjaReady skill list."}


def valid_body(**changes):
    body = {
        "title": "  Junior Backend Developer  ",
        "role_id": 4,
        "location": "Selangor",
        "employment_type": "full_time",
        "description": f"  {DESCRIPTION}  ",
        "skill_ids": [17, 3, 42],
    }
    body.update(changes)
    return body


def database_with(roles=(4,), skills=(3, 17, 42), updated=True, status=None):
    def answer(sql, params):
        if sql == update_listing.ROLE:
            return [{"role_id": params["role_id"]}] if params["role_id"] in roles else []
        if sql == update_listing.SKILLS:
            ids = [int(value) for value in params["skill_ids"].split(",")]
            return [{"skill_id": skill_id} for skill_id in ids if skill_id in skills]
        if sql == update_listing.UPDATE_LISTING:
            return [{"listing_id": params["listing_id"]}] if updated else []
        if sql == update_listing.LISTING_STATUS:
            return [{"status": status}] if status else []
        raise AssertionError(f"Unexpected query: {sql}")
    return FakeDatabase(answer)


def event(body, listing_id="12", group="recruiter"):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    raw = body if isinstance(body, str) else json.dumps(body)
    return {
        "routeKey": ROUTE,
        "pathParameters": {"listing_id": listing_id},
        "body": raw,
        "requestContext": {"authorizer": {"jwt": {"claims": claims}}},
    }


def call(monkeypatch, database, body, **options):
    monkeypatch.setattr(update_listing, "run_query", database)
    response = update_listing.handler(event(body, **options), None)
    return response["statusCode"], json.loads(response["body"])


def writes(database):
    return [(sql, params) for sql, params in database.queries if sql == update_listing.UPDATE_LISTING]


def test_a_valid_edit_updates_the_listing_and_its_skills_in_one_statement(monkeypatch):
    database = database_with()
    status, body = call(monkeypatch, database, valid_body())

    assert status == 200 and body == {"listing_id": 12}
    [(sql, params)] = writes(database)
    assert params == {
        "listing_id": 12,
        "user_id": USER_ID,
        "role_id": 4,
        "title": "Junior Backend Developer",
        "description": DESCRIPTION.strip(),
        "location": "Selangor",
        "employment_type": "full_time",
        "skill_ids": "17,3,42",
    }
    assert sql.strip().startswith("WITH updated AS (")


def test_the_role_and_skills_are_checked_before_the_one_write(monkeypatch):
    database = database_with()
    call(monkeypatch, database, valid_body())

    assert [sql for sql, _ in database.queries] == [
        update_listing.ROLE,
        update_listing.SKILLS,
        update_listing.UPDATE_LISTING,
    ]


def test_ownership_open_status_and_the_skill_lock_are_enforced_inside_the_update():
    sql = update_listing.UPDATE_LISTING
    assert "WHERE jl.listing_id = :listing_id" in sql
    assert "AND jl.recruiter_id = CAST(:user_id AS uuid)" in sql
    assert "AND jl.status = 'open'" in sql
    assert "NOT EXISTS (SELECT 1 FROM applications a WHERE a.listing_id = jl.listing_id)" in sql
    assert "OR ARRAY(SELECT ls.skill_id FROM listing_skills ls WHERE ls.listing_id = jl.listing_id ORDER BY ls.skill_id)" in sql
    assert "= ARRAY(SELECT id FROM unnest(CAST(string_to_array(:skill_ids, ',') AS bigint[])) AS id ORDER BY id)" in sql


def test_skills_are_replaced_as_a_diff_only_when_the_listing_was_updated():
    sql = update_listing.UPDATE_LISTING
    assert "DELETE FROM listing_skills ls\n    USING updated" in sql
    assert "AND ls.skill_id <> ALL (CAST(string_to_array(:skill_ids, ',') AS bigint[]))" in sql
    assert "FROM updated CROSS JOIN unnest(CAST(string_to_array(:skill_ids, ',') AS bigint[])) AS skill_id" in sql
    assert "ON CONFLICT (listing_id, skill_id) DO NOTHING" in sql
    assert "status = " not in sql.split("SET", 1)[1].split("WHERE", 1)[0]


def test_an_unchanged_skill_set_in_another_order_is_saved_on_a_listing_with_applicants(monkeypatch):
    status, body = call(monkeypatch, database_with(updated=True), valid_body(skill_ids=[42, 17, 3]))
    assert status == 200 and body == {"listing_id": 12}


@pytest.mark.parametrize(
    ("status", "code", "message"),
    [(None, 404, NOT_FOUND), ("closed", 409, CLOSED), ("open", 409, LOCKED)],
)
def test_a_refused_update_reads_the_status_to_say_why(monkeypatch, status, code, message):
    database = database_with(updated=False, status=status)
    response_status, body = call(monkeypatch, database, valid_body())

    assert response_status == code and body == message
    assert database.queries[-1] == (update_listing.LISTING_STATUS, {"listing_id": 12, "user_id": USER_ID})
    assert "recruiter_id = CAST(:user_id AS uuid)" in update_listing.LISTING_STATUS


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"title": ""}, "Enter a job title."),
        ({"title": None}, "Enter a job title."),
        ({"title": "x" * 121}, "Shorten the job title to 120 characters or fewer."),
        ({"role_id": "4"}, "Choose the role this job belongs to."),
        ({"location": "Singapore"}, "Choose a location from the list."),
        ({"employment_type": "Full-time"}, "Choose an employment type from the list."),
        ({"description": "x" * 199}, "Write at least 200 characters so skills can be detected. You have 199."),
        ({"description": "x" * 5001}, "Shorten the description to 5,000 characters or fewer. You have 5,001."),
        ({"skill_ids": []}, "Add at least one skill before you save this listing."),
        ({"skill_ids": None}, "Add at least one skill before you save this listing."),
        ({"skill_ids": [3, 3]}, "Choose skills from the KerjaReady skill list."),
        ({"skill_ids": ["3"]}, "Choose skills from the KerjaReady skill list."),
    ],
)
def test_each_rule_gives_its_message_without_a_query(monkeypatch, changes, message):
    database = database_with()
    status, body = call(monkeypatch, database, valid_body(**changes))

    assert status == 400 and body == {"message": message}
    assert database.queries == []


@pytest.mark.parametrize("body", ["not json", "[]", "null"])
def test_a_body_that_is_not_a_json_object_gives_400(monkeypatch, body):
    database = database_with()
    status, response = call(monkeypatch, database, body)

    assert status == 400 and response == {"message": "Check the listing details and try again."}
    assert database.queries == []


def test_a_role_that_does_not_exist_gives_400_without_a_write(monkeypatch):
    database = database_with(roles=())
    status, body = call(monkeypatch, database, valid_body())
    assert status == 400 and body == ROLE_MESSAGE and writes(database) == []


def test_a_skill_that_does_not_exist_gives_400_without_a_write(monkeypatch):
    database = database_with(skills=(3, 17))
    status, body = call(monkeypatch, database, valid_body())
    assert status == 400 and body == SKILLS_MESSAGE and writes(database) == []


@pytest.mark.parametrize("listing_id", ["abc", "0", "-3", "", "1" * 19, None])
def test_an_invalid_id_gives_404_without_a_query(monkeypatch, listing_id):
    database = database_with()
    status, body = call(monkeypatch, database, valid_body(), listing_id=listing_id)
    assert status == 404 and body == NOT_FOUND and database.queries == []


def test_nothing_from_the_body_is_logged(monkeypatch, capsys):
    call(monkeypatch, database_with(), valid_body())
    call(monkeypatch, database_with(updated=False, status="open"), valid_body())
    call(monkeypatch, database_with(), valid_body(title=""))
    assert capsys.readouterr().out == ""


def test_a_candidate_cannot_edit_a_listing(monkeypatch):
    database = database_with()
    status, _ = call(monkeypatch, database, valid_body(), group="candidate")
    assert status == 403 and database.queries == []

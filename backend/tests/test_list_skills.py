import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function

list_skills = load_function("list-skills")
SKILLS = [{"skill_id": 244, "name": "Agile"}, {"skill_id": 1, "name": "Python"}]


def event(groups):
    claims = {"sub": USER_ID, "cognito:groups": groups}
    return {"routeKey": "GET /skills", "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}


def call(monkeypatch, groups):
    database = FakeDatabase(lambda sql, params: SKILLS)
    monkeypatch.setattr(list_skills, "run_query", database)
    response = list_skills.handler(event(groups), None)
    return response["statusCode"], json.loads(response["body"]), database


@pytest.mark.parametrize("groups", ["[recruiter]", "[candidate]"])
def test_any_signed_in_user_gets_the_skills_ordered_by_name(monkeypatch, groups):
    status, body, database = call(monkeypatch, groups)

    assert status == 200 and body == {"skills": SKILLS}
    assert database.queries == [("SELECT skill_id, name FROM skills ORDER BY name", {})]


def test_a_user_with_no_group_gets_403(monkeypatch):
    status, _, database = call(monkeypatch, "[]")
    assert status == 403 and database.queries == []

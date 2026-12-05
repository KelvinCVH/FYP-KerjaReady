import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function

get_application_resume = load_function("get-application-resume")
RESUME_SQL = get_application_resume.RESUME
ROUTE = "GET /recruiter/applications/{application_id}/resume"
OTHER_USER_ID = "22222222-2222-2222-2222-222222222222"
NOT_FOUND = {"message": "We couldn't find this application."}
SIGNED_URL = "https://example.test/signed-link"

APPLICATIONS = {
    61: (USER_ID, "resumes/aaaa/331.pdf", "Nurul_Aina_Resume_v3.pdf"),
    70: (OTHER_USER_ID, "resumes/bbbb/900.pdf", "Someone_Else.pdf"),
}


class Resumes:
    def __init__(self):
        self.database = FakeDatabase(self.answer)

    def answer(self, sql, params):
        if sql != RESUME_SQL:
            raise AssertionError(f"Unexpected query: {sql}")
        found = APPLICATIONS.get(params["application_id"])
        if found is None or found[0] != params["user_id"]:
            return []
        return [{"s3_key": found[1], "file_name": found[2]}]


@pytest.fixture
def links(monkeypatch):
    calls = []

    def view_url(s3_key, expires_in):
        calls.append((s3_key, expires_in))
        return SIGNED_URL

    monkeypatch.setattr(get_application_resume, "view_url", view_url)
    return calls


def event(application_id, group="recruiter"):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    result = {"routeKey": ROUTE, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}
    if group is None:
        del claims["cognito:groups"]
    if application_id is not None:
        result["pathParameters"] = {"application_id": application_id}
    return result


def call(monkeypatch, resumes, application_id, group="recruiter"):
    monkeypatch.setattr(get_application_resume, "run_query", resumes.database)
    response = get_application_resume.handler(event(application_id, group), None)
    return response["statusCode"], json.loads(response["body"])


def test_the_owning_recruiter_gets_a_five_minute_link_to_the_submitted_resume(monkeypatch, links):
    resumes = Resumes()
    status, body = call(monkeypatch, resumes, "61")

    assert status == 200
    assert body == {"url": SIGNED_URL, "file_name": "Nurul_Aina_Resume_v3.pdf"}
    assert links == [("resumes/aaaa/331.pdf", 300)]
    assert resumes.database.queries == [(RESUME_SQL, {"application_id": 61, "user_id": USER_ID})]


def test_the_resume_is_found_through_the_callers_listing_and_the_applicants_own_resume():
    assert "WHERE a.application_id = :application_id AND jl.recruiter_id = CAST(:user_id AS uuid)" in RESUME_SQL
    assert "JOIN job_listings jl ON jl.listing_id = a.listing_id" in RESUME_SQL
    assert "JOIN resumes res ON res.resume_id = a.resume_id AND res.candidate_id = a.candidate_id" in RESUME_SQL


def test_a_closed_listings_applicant_resume_still_opens():
    assert "jl.status" not in RESUME_SQL and "'open'" not in RESUME_SQL


@pytest.mark.parametrize("application_id", ["70", "999"])
def test_another_recruiters_or_a_missing_application_gives_404(monkeypatch, links, application_id):
    status, body = call(monkeypatch, Resumes(), application_id)

    assert status == 404 and body == NOT_FOUND
    assert links == []


@pytest.mark.parametrize("application_id", ["abc", "0", "-1", "1.5", "01", "1" * 19, "", None])
def test_an_invalid_id_gives_404_without_a_query(monkeypatch, links, application_id):
    resumes = Resumes()
    status, body = call(monkeypatch, resumes, application_id)

    assert status == 404 and body == NOT_FOUND
    assert resumes.database.queries == [] and links == []


@pytest.mark.parametrize("group", ["candidate", None])
def test_only_a_recruiter_can_open_a_resume(monkeypatch, links, group):
    resumes = Resumes()
    status, body = call(monkeypatch, resumes, "61", group)

    assert status == 403 and body == {"message": "You don't have access to this."}
    assert resumes.database.queries == [] and links == []


def test_the_storage_key_never_comes_back_and_nothing_is_logged(monkeypatch, links, capsys):
    _, body = call(monkeypatch, Resumes(), "61")
    call(monkeypatch, Resumes(), "70")

    assert "resumes/" not in json.dumps(body)
    assert capsys.readouterr().out == ""

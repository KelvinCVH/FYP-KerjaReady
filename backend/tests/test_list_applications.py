import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function

list_applications = load_function("list-applications")
ROUTE = "GET /candidate/applications"
OTHER_USER_ID = "22222222-2222-2222-2222-222222222222"
FIELDS = {
    "listing_id",
    "title",
    "company_name",
    "role_title",
    "listing_open",
    "applied_at",
    "status",
    "decided_at",
    "decision_reason",
    "resume",
}
ACCEPTED_REASON = "Your API and MongoDB projects fit our ordering service well. We will email you to arrange an interview."
REJECTED_REASON = "This role needs more hands-on work with Java and Spring Boot than your resume shows."

ROWS = [
    {
        "listing_id": 12,
        "title": "Junior Backend Developer",
        "company_name": "Nexa Logistics Sdn Bhd",
        "role_title": "Backend Developer",
        "listing_status": "open",
        "applied_at": "2026-12-04T03:15:00Z",
        "status": "submitted",
        "resume_id": 331,
        "file_name": "Nurul_Aina_Resume_v3.pdf",
    },
    {
        "listing_id": 15,
        "title": "Backend Developer Intern",
        "company_name": "Kopi Cloud Sdn Bhd",
        "role_title": "Backend Developer",
        "listing_status": "open",
        "applied_at": "2026-12-01T02:10:00Z",
        "status": "accepted",
        "decided_at": "2026-12-03T06:00:00Z",
        "decision_reason": ACCEPTED_REASON,
        "resume_id": 331,
        "file_name": "Nurul_Aina_Resume_v3.pdf",
    },
    {
        "listing_id": 9,
        "title": "Graduate Software Engineer (Backend)",
        "company_name": "Teras Fintech Sdn Bhd",
        "role_title": "Backend Developer",
        "listing_status": "closed",
        "applied_at": "2026-11-26T01:30:00Z",
        "status": "rejected",
        "decided_at": "2026-12-02T08:20:00Z",
        "decision_reason": REJECTED_REASON,
        "resume_id": 331,
        "file_name": "Nurul_Aina_Resume_v3.pdf",
    },
    {
        "listing_id": 7,
        "title": "Data Analyst Intern",
        "company_name": "Nexa Logistics Sdn Bhd",
        "role_title": "Data Analyst",
        "listing_status": "open",
        "applied_at": "2026-11-20T04:00:00Z",
        "status": "rejected",
        "decided_at": "2026-11-28T05:45:00Z",
        "decision_reason": None,
        "resume_id": 318,
        "file_name": "Nurul_Aina_Resume_v2.pdf",
    },
    {
        "listing_id": 4,
        "title": "QA Engineer",
        "company_name": "Nexa Logistics Sdn Bhd",
        "role_title": "QA / Software Tester",
        "listing_status": "closed",
        "applied_at": "2026-11-10T09:00:00Z",
        "status": "submitted",
        "resume_id": 318,
        "file_name": "Nurul_Aina_Resume_v2.pdf",
    },
]

APPLICATIONS = [
    {
        "listing_id": 12,
        "title": "Junior Backend Developer",
        "company_name": "Nexa Logistics Sdn Bhd",
        "role_title": "Backend Developer",
        "listing_open": True,
        "applied_at": "2026-12-04T03:15:00Z",
        "status": "submitted",
        "decided_at": None,
        "decision_reason": None,
        "resume": {"resume_id": 331, "file_name": "Nurul_Aina_Resume_v3.pdf"},
    },
    {
        "listing_id": 15,
        "title": "Backend Developer Intern",
        "company_name": "Kopi Cloud Sdn Bhd",
        "role_title": "Backend Developer",
        "listing_open": True,
        "applied_at": "2026-12-01T02:10:00Z",
        "status": "accepted",
        "decided_at": "2026-12-03T06:00:00Z",
        "decision_reason": ACCEPTED_REASON,
        "resume": {"resume_id": 331, "file_name": "Nurul_Aina_Resume_v3.pdf"},
    },
    {
        "listing_id": 9,
        "title": "Graduate Software Engineer (Backend)",
        "company_name": "Teras Fintech Sdn Bhd",
        "role_title": "Backend Developer",
        "listing_open": False,
        "applied_at": "2026-11-26T01:30:00Z",
        "status": "rejected",
        "decided_at": "2026-12-02T08:20:00Z",
        "decision_reason": REJECTED_REASON,
        "resume": {"resume_id": 331, "file_name": "Nurul_Aina_Resume_v3.pdf"},
    },
    {
        "listing_id": 7,
        "title": "Data Analyst Intern",
        "company_name": "Nexa Logistics Sdn Bhd",
        "role_title": "Data Analyst",
        "listing_open": True,
        "applied_at": "2026-11-20T04:00:00Z",
        "status": "rejected",
        "decided_at": "2026-11-28T05:45:00Z",
        "decision_reason": None,
        "resume": {"resume_id": 318, "file_name": "Nurul_Aina_Resume_v2.pdf"},
    },
    {
        "listing_id": 4,
        "title": "QA Engineer",
        "company_name": "Nexa Logistics Sdn Bhd",
        "role_title": "QA / Software Tester",
        "listing_open": False,
        "applied_at": "2026-11-10T09:00:00Z",
        "status": "submitted",
        "decided_at": None,
        "decision_reason": None,
        "resume": {"resume_id": 318, "file_name": "Nurul_Aina_Resume_v2.pdf"},
    },
]

OTHER_ROW = {
    **ROWS[0],
    "listing_id": 30,
    "title": "Cloud Support Intern",
    "applied_at": "2026-12-04T05:00:00Z",
    "status": "accepted",
    "decided_at": "2026-12-04T06:00:00Z",
    "decision_reason": "Another candidate's reason.",
    "resume_id": 900,
    "file_name": "Someone_Else.pdf",
}


class Applications:
    def __init__(self, table=None):
        self.table = table if table is not None else [(USER_ID, row) for row in ROWS] + [(OTHER_USER_ID, OTHER_ROW)]
        self.database = FakeDatabase(self.answer)

    def answer(self, sql, params):
        if sql == list_applications.APPLICATIONS:
            return [row for candidate_id, row in self.table if candidate_id == params["user_id"]]
        raise AssertionError(f"Unexpected query: {sql}")


def event(group="candidate", query=None, body=None):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    result = {"routeKey": ROUTE, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}
    if group is None:
        del claims["cognito:groups"]
    if query is not None:
        result["queryStringParameters"] = query
    if body is not None:
        result["body"] = json.dumps(body)
    return result


def call(monkeypatch, applications, **options):
    monkeypatch.setattr(list_applications, "run_query", applications.database)
    response = list_applications.handler(event(**options), None)
    return response["statusCode"], json.loads(response["body"])


def only(row):
    return Applications([(USER_ID, row)])


def select_list(sql):
    return sql.split("FROM applications", 1)[0]


def test_every_application_comes_back_in_the_query_order_with_every_field(monkeypatch):
    status, body = call(monkeypatch, Applications())

    assert status == 200
    assert body == {"applications": APPLICATIONS}


def test_the_list_takes_one_query_for_the_caller(monkeypatch):
    applications = Applications()
    call(monkeypatch, applications)

    assert applications.database.queries == [(list_applications.APPLICATIONS, {"user_id": USER_ID})]


def test_another_candidates_applications_never_come_back(monkeypatch):
    _, body = call(monkeypatch, Applications(), query={"user_id": OTHER_USER_ID}, body={"user_id": OTHER_USER_ID})

    assert [item["listing_id"] for item in body["applications"]] == [12, 15, 9, 7, 4]
    assert "Someone_Else.pdf" not in json.dumps(body)
    assert "Another candidate" not in json.dumps(body)


def test_a_candidate_with_no_applications_gets_an_empty_list(monkeypatch):
    status, body = call(monkeypatch, Applications([(OTHER_USER_ID, OTHER_ROW)]))
    assert status == 200 and body == {"applications": []}


def test_only_the_callers_applications_are_read_newest_first():
    sql = list_applications.APPLICATIONS
    assert "WHERE a.candidate_id = CAST(:user_id AS uuid)" in sql
    assert "ORDER BY a.applied_at DESC, a.application_id DESC" in sql


def test_closed_listings_are_not_filtered_out():
    assert "'open'" not in list_applications.APPLICATIONS
    assert "WHERE a.candidate_id = CAST(:user_id AS uuid)\nORDER BY" in list_applications.APPLICATIONS


@pytest.mark.parametrize(("listing_status", "listing_open"), [("open", True), ("closed", False)])
def test_each_application_says_whether_its_listing_is_open(monkeypatch, listing_status, listing_open):
    _, body = call(monkeypatch, only({**ROWS[0], "listing_status": listing_status}))
    assert body["applications"][0]["listing_open"] is listing_open


def test_the_submitted_resume_must_belong_to_the_applicant():
    sql = list_applications.APPLICATIONS
    assert "JOIN resumes res ON res.resume_id = a.resume_id AND res.candidate_id = a.candidate_id" in sql


def test_a_submitted_application_has_no_decision_even_if_the_row_holds_one(monkeypatch):
    row = {**ROWS[0], "decided_at": "2026-12-04T06:00:00Z", "decision_reason": "Left over."}
    _, body = call(monkeypatch, only(row))

    [item] = body["applications"]
    assert item["status"] == "submitted"
    assert item["decided_at"] is None and item["decision_reason"] is None


@pytest.mark.parametrize("status", ["accepted", "rejected"])
@pytest.mark.parametrize("reason", ["", "   ", "\n\t", None, "missing"])
def test_a_decision_with_a_blank_reason_returns_null(monkeypatch, status, reason):
    row = {**ROWS[1], "status": status, "decision_reason": reason}
    if reason == "missing":
        del row["decision_reason"]
    _, body = call(monkeypatch, only(row))

    [item] = body["applications"]
    assert item["decision_reason"] is None
    assert item["decided_at"] == "2026-12-03T06:00:00Z"


def test_a_given_reason_comes_back_unchanged(monkeypatch):
    reason = "  Strong SQL work.\nWe will email you about the next step.  "
    _, body = call(monkeypatch, only({**ROWS[2], "decision_reason": reason}))
    assert body["applications"][0]["decision_reason"] == reason


def test_a_decision_without_a_decided_at_column_still_returns_null(monkeypatch):
    row = {key: value for key, value in ROWS[1].items() if key != "decided_at"}
    _, body = call(monkeypatch, only(row))
    assert body["applications"][0]["decided_at"] is None


def test_each_application_carries_only_its_own_fields(monkeypatch):
    _, body = call(monkeypatch, Applications())

    for item in body["applications"]:
        assert set(item) == FIELDS
        assert set(item["resume"]) == {"resume_id", "file_name"}


def test_no_recruiter_or_private_fields_are_read():
    selected = select_list(list_applications.APPLICATIONS)
    for column in ("email", "full_name", "recruiter_id", "application_id", "candidate_id", "u.user_id"):
        assert column not in selected
    for other in ("match_results", "resume_skills", "extracted_text", "s3_key", "*"):
        assert other not in list_applications.APPLICATIONS


@pytest.mark.parametrize("group", ["recruiter", None])
def test_only_a_candidate_can_list_applications(monkeypatch, group):
    applications = Applications()
    status, body = call(monkeypatch, applications, group=group)

    assert status == 403 and body == {"message": "You don't have access to this."}
    assert applications.database.queries == []


def test_nothing_is_logged(monkeypatch, capsys):
    call(monkeypatch, Applications())
    call(monkeypatch, Applications([]))
    call(monkeypatch, only({**ROWS[2], "decision_reason": "Private reason."}))
    assert capsys.readouterr().out == ""

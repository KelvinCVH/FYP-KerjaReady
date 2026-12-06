import base64
import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function

decide_application = load_function("decide-application")
DECIDE_SQL = decide_application.DECIDE
OWN_SQL = decide_application.OWN_APPLICATION
ROUTE = "POST /recruiter/applications/{application_id}/decision"
OTHER_USER_ID = "22222222-2222-2222-2222-222222222222"
DECIDED_AT = "2026-12-05T03:00:00Z"
NOT_FOUND = {"message": "We couldn't find this application."}
NO_DECISION = {"message": "Choose accept or reject."}
NO_REASON = {"message": "Choose a reason for rejecting."}
NO_OTHER_NOTE = {"message": "Add a note when the reason is Other."}
LONG_NOTE = {"message": "Shorten the note to 500 characters or fewer."}
INVALID = {"message": "Check the request and try again."}
ALREADY_DECIDED = {"message": "This application already has a decision."}
PRESETS = [
    "Required skills for this role are not evidenced in your resume.",
    "Another applicant was a closer match for this role.",
    "The position has been filled.",
    "This role needs more experience than your resume shows.",
]
QUEUE_URL = "https://sqs.ap-southeast-5.amazonaws.com/123456789012/kerjaready-decision-email"
CANDIDATE_EMAIL = "nurul.aina@example.com"


class FakeSqs:
    def __init__(self, error=None):
        self.calls = []
        self.error = error

    def send_message(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return {"MessageId": "5fea7756-0ea4-451a-a703-a558b933e274"}


@pytest.fixture(autouse=True)
def sqs(monkeypatch):
    client = FakeSqs()
    monkeypatch.setenv("DECISION_EMAIL_QUEUE_URL", QUEUE_URL)
    monkeypatch.setattr(decide_application, "_sqs", client)
    return client


class Applications:
    def __init__(self):
        self.rows = {
            61: {"recruiter_id": USER_ID, "listing_status": "open", "status": "submitted", "reason": None, "decided_at": None},
            62: {
                "recruiter_id": USER_ID,
                "listing_status": "open",
                "status": "accepted",
                "reason": "Earlier note.",
                "decided_at": "2026-12-04T02:00:00Z",
            },
            63: {"recruiter_id": USER_ID, "listing_status": "closed", "status": "submitted", "reason": None, "decided_at": None},
            70: {
                "recruiter_id": OTHER_USER_ID,
                "listing_status": "open",
                "status": "submitted",
                "reason": None,
                "decided_at": None,
            },
        }
        self.database = FakeDatabase(self.answer)

    def owned(self, params):
        row = self.rows.get(params["application_id"])
        return row if row is not None and row["recruiter_id"] == params["user_id"] else None

    def answer(self, sql, params):
        if sql == DECIDE_SQL:
            row = self.owned(params)
            if row is None or row["status"] != "submitted":
                return []
            row.update(status=params["decision"], reason=params["reason"], decided_at=DECIDED_AT)
            return [{"status": row["status"], "decided_at": row["decided_at"]}]
        if sql == OWN_SQL:
            row = self.owned(params)
            return [] if row is None else [{"status": row["status"]}]
        raise AssertionError(f"Unexpected query: {sql}")


def event(application_id="61", body=None, group="recruiter", raw=None):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    result = {"routeKey": ROUTE, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}
    if group is None:
        del claims["cognito:groups"]
    if application_id is not None:
        result["pathParameters"] = {"application_id": application_id}
    if raw is not None:
        result["body"] = raw
    elif body is not None:
        result["body"] = json.dumps(body)
    return result


def call(monkeypatch, applications, **options):
    monkeypatch.setattr(decide_application, "run_query", applications.database)
    response = decide_application.handler(event(**options), None)
    return response["statusCode"], json.loads(response["body"])


def decide(monkeypatch, body, application_id="61"):
    applications = Applications()
    status, response = call(monkeypatch, applications, application_id=application_id, body=body)
    return status, response, applications


def test_accepting_without_a_note_saves_no_reason(monkeypatch):
    status, body, applications = decide(monkeypatch, {"decision": "accepted"})

    assert status == 200 and body == {"status": "accepted", "decided_at": DECIDED_AT}
    assert applications.rows[61]["status"] == "accepted" and applications.rows[61]["reason"] is None
    assert applications.database.queries == [
        (DECIDE_SQL, {"application_id": 61, "user_id": USER_ID, "decision": "accepted", "reason": None})
    ]


@pytest.mark.parametrize("note", ["", "   ", "\n\t", None])
def test_accepting_with_a_blank_note_saves_no_reason(monkeypatch, note):
    status, _, applications = decide(monkeypatch, {"decision": "accepted", "note": note})
    assert status == 200 and applications.rows[61]["reason"] is None


def test_accepting_with_a_note_saves_the_trimmed_note(monkeypatch):
    note = "  Strong API work.\nWe will email you to arrange an interview.  "
    _, _, applications = decide(monkeypatch, {"decision": "accepted", "note": note})
    assert applications.rows[61]["reason"] == "Strong API work.\nWe will email you to arrange an interview."


@pytest.mark.parametrize("reason_id", [None, True, 5, "1", 4])
def test_accepting_ignores_the_reason(monkeypatch, reason_id):
    status, _, applications = decide(monkeypatch, {"decision": "accepted", "reason_id": reason_id})
    assert status == 200 and applications.rows[61]["reason"] is None


@pytest.mark.parametrize(("reason_id", "preset"), list(enumerate(PRESETS)))
def test_rejecting_with_a_preset_saves_it_as_a_sentence(monkeypatch, reason_id, preset):
    status, body, applications = decide(monkeypatch, {"decision": "rejected", "reason_id": reason_id})

    assert status == 200 and body == {"status": "rejected", "decided_at": DECIDED_AT}
    assert applications.rows[61]["status"] == "rejected"
    assert applications.rows[61]["reason"] == preset


@pytest.mark.parametrize(("reason_id", "preset"), list(enumerate(PRESETS)))
def test_rejecting_with_a_preset_and_a_note_saves_both_with_a_blank_line(monkeypatch, reason_id, preset):
    body = {"decision": "rejected", "reason_id": reason_id, "note": "  Keep building backend projects.  "}
    _, _, applications = decide(monkeypatch, body)
    assert applications.rows[61]["reason"] == f"{preset}\n\nKeep building backend projects."


@pytest.mark.parametrize("note", ["", "  ", None])
def test_a_blank_note_with_a_preset_saves_the_preset_only(monkeypatch, note):
    _, _, applications = decide(monkeypatch, {"decision": "rejected", "reason_id": 2, "note": note})
    assert applications.rows[61]["reason"] == PRESETS[2]


def test_rejecting_with_other_saves_the_note_only(monkeypatch):
    body = {"decision": "rejected", "reason_id": 4, "note": "  We need someone who can start in January.  "}
    status, _, applications = decide(monkeypatch, body)

    assert status == 200
    assert applications.rows[61]["reason"] == "We need someone who can start in January."


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ({}, NO_DECISION),
        ({"decision": "Accepted"}, NO_DECISION),
        ({"decision": "submitted"}, NO_DECISION),
        ({"decision": "accept"}, NO_DECISION),
        ({"decision": ["accepted"]}, NO_DECISION),
        ({"decision": None}, NO_DECISION),
        ({"decision": True}, NO_DECISION),
        ({"decision": "rejected"}, NO_REASON),
        ({"decision": "rejected", "reason_id": None}, NO_REASON),
        ({"decision": "rejected", "reason_id": True}, NO_REASON),
        ({"decision": "rejected", "reason_id": False}, NO_REASON),
        ({"decision": "rejected", "reason_id": "1"}, NO_REASON),
        ({"decision": "rejected", "reason_id": 1.0}, NO_REASON),
        ({"decision": "rejected", "reason_id": 5}, NO_REASON),
        ({"decision": "rejected", "reason_id": -1}, NO_REASON),
        ({"decision": "accepted", "note": 42}, INVALID),
        ({"decision": "rejected", "reason_id": 0, "note": ["Too short."]}, INVALID),
        ({"decision": "accepted", "note": "a" * 501}, LONG_NOTE),
        ({"decision": "rejected", "reason_id": 0, "note": "a" * 501}, LONG_NOTE),
        ({"decision": "rejected", "reason_id": 4, "note": "a" * 501}, LONG_NOTE),
        ({"decision": "rejected", "reason_id": 4}, NO_OTHER_NOTE),
        ({"decision": "rejected", "reason_id": 4, "note": None}, NO_OTHER_NOTE),
        ({"decision": "rejected", "reason_id": 4, "note": ""}, NO_OTHER_NOTE),
        ({"decision": "rejected", "reason_id": 4, "note": " \n "}, NO_OTHER_NOTE),
    ],
)
def test_each_invalid_request_gives_its_message_without_a_query(monkeypatch, body, message):
    status, response, applications = decide(monkeypatch, body)

    assert status == 400 and response == message
    assert applications.database.queries == []
    assert applications.rows[61]["status"] == "submitted"


@pytest.mark.parametrize("raw", ["", "not json", "[]", '"accepted"', None])
def test_a_body_that_is_not_a_json_object_is_read_as_empty(monkeypatch, raw):
    applications = Applications()
    status, response = call(monkeypatch, applications, raw=raw)
    assert status == 400 and response == NO_DECISION


def test_a_base64_body_is_read(monkeypatch):
    raw = base64.b64encode(json.dumps({"decision": "accepted"}).encode()).decode()
    applications = Applications()
    monkeypatch.setattr(decide_application, "run_query", applications.database)
    request = {**event(raw=raw), "isBase64Encoded": True}
    response = decide_application.handler(request, None)
    assert response["statusCode"] == 200


@pytest.mark.parametrize(
    "note",
    ["a" * 500, "  " + "a" * 500 + " " * 98, "\U0001F600" * 500],
)
def test_a_note_of_up_to_500_characters_after_trimming_is_saved(monkeypatch, note):
    status, _, applications = decide(monkeypatch, {"decision": "rejected", "reason_id": 4, "note": note})

    assert status == 200
    assert applications.rows[61]["reason"] == note.strip()


def test_an_application_with_a_decision_gives_409_and_keeps_it(monkeypatch):
    status, body, applications = decide(monkeypatch, {"decision": "rejected", "reason_id": 1}, application_id="62")

    assert status == 409 and body == ALREADY_DECIDED
    assert [sql for sql, _ in applications.database.queries] == [DECIDE_SQL, OWN_SQL]
    assert applications.rows[62]["status"] == "accepted" and applications.rows[62]["reason"] == "Earlier note."


@pytest.mark.parametrize("application_id", ["70", "999"])
def test_another_recruiters_or_a_missing_application_gives_404(monkeypatch, application_id):
    status, body, applications = decide(monkeypatch, {"decision": "accepted"}, application_id=application_id)

    assert status == 404 and body == NOT_FOUND
    assert [sql for sql, _ in applications.database.queries] == [DECIDE_SQL, OWN_SQL]
    assert applications.rows[70]["status"] == "submitted"


def test_an_applicant_on_a_closed_listing_can_still_be_decided(monkeypatch):
    status, body, applications = decide(monkeypatch, {"decision": "accepted"}, application_id="63")

    assert status == 200 and body["status"] == "accepted"
    assert applications.rows[63]["status"] == "accepted"
    assert "jl.status" not in DECIDE_SQL and "'open'" not in DECIDE_SQL


def test_one_update_decides_only_a_submitted_application_on_the_callers_listing():
    assert DECIDE_SQL.count("UPDATE") == 1 and DECIDE_SQL.lstrip().startswith("UPDATE applications a")
    assert "SET status = :decision, decision_reason = :reason, decided_at = now()" in DECIDE_SQL
    assert "AND a.status = 'submitted'" in DECIDE_SQL
    assert "AND jl.listing_id = a.listing_id" in DECIDE_SQL
    assert "AND jl.recruiter_id = CAST(:user_id AS uuid)" in DECIDE_SQL
    assert "WHERE a.application_id = :application_id AND jl.recruiter_id = CAST(:user_id AS uuid)" in OWN_SQL
    assert "UPDATE" not in OWN_SQL


@pytest.mark.parametrize("application_id", ["abc", "0", "-1", "1.5", "1" * 19, "", None])
def test_an_invalid_id_gives_404_without_a_query(monkeypatch, application_id):
    applications = Applications()
    status, body = call(monkeypatch, applications, application_id=application_id, body={"decision": "accepted"})

    assert status == 404 and body == NOT_FOUND
    assert applications.database.queries == []


@pytest.mark.parametrize("group", ["candidate", None])
def test_only_a_recruiter_can_decide(monkeypatch, group):
    applications = Applications()
    status, body = call(monkeypatch, applications, group=group, body={"decision": "accepted"})

    assert status == 403 and body == {"message": "You don't have access to this."}
    assert applications.database.queries == []


def test_nothing_is_logged(monkeypatch, capsys):
    decide(monkeypatch, {"decision": "rejected", "reason_id": 4, "note": "Private note."})
    decide(monkeypatch, {"decision": "accepted", "note": "Private note."}, application_id="62")
    decide(monkeypatch, {"decision": "accepted"}, application_id="70")
    decide(monkeypatch, {"decision": "rejected", "reason_id": 4})
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    ("body", "application_id"),
    [
        ({"decision": "accepted"}, "61"),
        ({"decision": "rejected", "reason_id": 0, "note": "Keep building."}, "61"),
        ({"decision": "accepted"}, "63"),
    ],
)
def test_a_saved_decision_queues_one_email_message(monkeypatch, sqs, body, application_id):
    status, response, applications = decide(monkeypatch, body, application_id=application_id)

    assert status == 200 and response == {"status": body["decision"], "decided_at": DECIDED_AT}
    [message] = sqs.calls
    assert set(message) == {"QueueUrl", "MessageBody"}
    assert message["QueueUrl"] == QUEUE_URL
    assert json.loads(message["MessageBody"]) == {"application_id": int(application_id)}


@pytest.mark.parametrize(
    "options",
    [
        {"application_id": "62", "body": {"decision": "accepted"}},
        {"application_id": "70", "body": {"decision": "accepted"}},
        {"application_id": "999", "body": {"decision": "accepted"}},
        {"application_id": "abc", "body": {"decision": "accepted"}},
        {"application_id": None, "body": {"decision": "accepted"}},
        {"body": {}},
        {"body": {"decision": "rejected"}},
        {"body": {"decision": "rejected", "reason_id": 4}},
        {"body": {"decision": "accepted", "note": "a" * 501}},
        {"raw": "not json"},
        {"group": "candidate", "body": {"decision": "accepted"}},
        {"group": None, "body": {"decision": "accepted"}},
    ],
)
def test_no_email_is_queued_without_a_saved_decision(monkeypatch, sqs, options):
    applications = Applications()
    status, _ = call(monkeypatch, applications, **options)

    assert status in (400, 403, 404, 409)
    assert sqs.calls == []


def test_the_message_is_queued_after_the_decision_is_saved(monkeypatch, sqs):
    applications = Applications()
    saved_before_queueing = []
    sqs.send_message = lambda **kwargs: saved_before_queueing.append(applications.rows[61]["status"])

    call(monkeypatch, applications, body={"decision": "accepted"})

    assert saved_before_queueing == ["accepted"]


@pytest.mark.parametrize(
    "error",
    [RuntimeError(f"throttled while sending for {CANDIDATE_EMAIL}"), TimeoutError("read timed out")],
)
def test_a_decision_still_succeeds_when_its_email_cannot_be_queued(monkeypatch, capsys, error):
    monkeypatch.setattr(decide_application, "_sqs", FakeSqs(error=error))
    status, body, applications = decide(monkeypatch, {"decision": "rejected", "reason_id": 4, "note": "Private note."})

    assert status == 200 and body == {"status": "rejected", "decided_at": DECIDED_AT}
    assert applications.rows[61]["status"] == "rejected" and applications.rows[61]["reason"] == "Private note."
    out = capsys.readouterr().out
    assert json.loads(out) == {"decision_email": "not_queued", "application_id": 61, "error_type": type(error).__name__}
    assert CANDIDATE_EMAIL not in out and "Private note." not in out


def test_a_decision_still_succeeds_without_the_queue_url(monkeypatch, sqs, capsys):
    monkeypatch.delenv("DECISION_EMAIL_QUEUE_URL")
    status, body, applications = decide(monkeypatch, {"decision": "accepted"})

    assert status == 200 and body == {"status": "accepted", "decided_at": DECIDED_AT}
    assert applications.rows[61]["status"] == "accepted"
    assert sqs.calls == []
    assert json.loads(capsys.readouterr().out) == {
        "decision_email": "not_queued", "application_id": 61, "error_type": "KeyError"
    }


def test_a_decision_still_succeeds_when_the_queue_client_cannot_be_made(monkeypatch, capsys):
    def broken(*args, **kwargs):
        raise RuntimeError("no region")

    monkeypatch.setattr(decide_application, "_sqs", None)
    monkeypatch.setattr(decide_application.boto3, "client", broken)
    status, _, _ = decide(monkeypatch, {"decision": "accepted"})

    assert status == 200
    assert json.loads(capsys.readouterr().out)["decision_email"] == "not_queued"


def test_the_queue_client_gives_up_quickly_and_is_made_once(monkeypatch):
    made = []

    def client(service, **options):
        made.append((service, options))
        return FakeSqs()

    monkeypatch.setattr(decide_application, "_sqs", None)
    monkeypatch.setattr(decide_application.boto3, "client", client)

    first = decide_application._client()
    assert decide_application._client() is first
    [(service, options)] = made
    assert service == "sqs"
    config = options["config"]
    assert (config.connect_timeout, config.read_timeout) == (2, 3)
    assert config.retries == {"max_attempts": 2, "mode": "standard"}

import json
import re
import sys

import pytest
from botocore.exceptions import ClientError

from conftest import FUNCTIONS_DIR, FakeDatabase
from kerjaready_shared.data_api import DatabaseStarting

sys.path.insert(0, str(FUNCTIONS_DIR / "send-decision-email"))
import decision_email  # noqa: E402
import send_decision_email  # noqa: E402

DECISION_SQL = send_decision_email.DECISION
MARK_SQL = send_decision_email.MARK_EMAILED
SITE_URL = "https://kerjaready.me"
EMAIL_FROM = "KerjaReady <noreply@kerjaready.me>"
CONFIGURATION_SET = "kerjaready-email"
EMAIL = "nurul.aina@example.com"
REASON = "Required skills for this role are not evidenced in your resume.\n\nPrivate advice from the recruiter."


def application(status="accepted", reason=None, emailed=False):
    return {
        "status": status,
        "decision_reason": reason,
        "applied_at": "2026-12-02T03:15:00Z",
        "decided_at": "2026-12-05T03:00:00Z",
        "title": "Junior Backend Developer",
        "location": "Selangor",
        "company_name": "Nexa Logistics",
        "email": EMAIL,
        "emailed": emailed,
    }


class Applications:
    def __init__(self, rows=None, errors=None):
        self.rows = rows if rows is not None else {
            61: application(reason="Thank you for applying."),
            62: application(status="rejected", reason=REASON),
            63: application(emailed=True),
            64: application(status="submitted"),
        }
        self.errors = errors or {}
        self.database = FakeDatabase(self.answer)

    def answer(self, sql, params):
        if sql in self.errors:
            raise self.errors[sql]
        row = self.rows.get(params["application_id"])
        if sql == DECISION_SQL:
            return [] if row is None else [dict(row)]
        if sql == MARK_SQL:
            if row is not None:
                row["emailed"] = True
            return []
        raise AssertionError(f"Unexpected query: {sql}")

    def queries(self, sql):
        return [params for query, params in self.database.queries if query == sql]


class FakeSes:
    def __init__(self, error=None):
        self.calls = []
        self.error = error

    def send_email(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return {"MessageId": f"0100019a-message-{len(self.calls)}"}


@pytest.fixture(autouse=True)
def ses(monkeypatch):
    client = FakeSes()
    monkeypatch.setenv("SITE_URL", SITE_URL)
    monkeypatch.setenv("EMAIL_FROM", EMAIL_FROM)
    monkeypatch.setenv("EMAIL_CONFIGURATION_SET", CONFIGURATION_SET)
    monkeypatch.setattr(send_decision_email, "_ses", client)
    return client


def record(application_id, message_id="m-1", body=None):
    return {"messageId": message_id, "body": body if body is not None else json.dumps({"application_id": application_id})}


def run(monkeypatch, applications, *records):
    monkeypatch.setattr(send_decision_email, "run_query", applications.database)
    return send_decision_email.handler({"Records": list(records)}, None)


def logged(capsys):
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()]


def rejected_by_ses(message=f"Email address is not verified. The following identities failed the check: {EMAIL}"):
    return ClientError({"Error": {"Code": "MessageRejected", "Message": message}}, "SendEmail")


@pytest.mark.parametrize("application_id", [61, 62])
def test_a_decided_application_gets_one_email_then_is_marked(monkeypatch, ses, capsys, application_id):
    applications = Applications()
    expected = decision_email.build_email(applications.rows[application_id], SITE_URL)

    assert run(monkeypatch, applications, record(application_id)) == {"batchItemFailures": []}
    assert ses.calls == [{
        "FromEmailAddress": EMAIL_FROM,
        "Destination": {"ToAddresses": [EMAIL]},
        "Content": {"Simple": {
            "Subject": {"Data": expected["subject"], "Charset": "UTF-8"},
            "Body": {
                "Html": {"Data": expected["html"], "Charset": "UTF-8"},
                "Text": {"Data": expected["text"], "Charset": "UTF-8"},
            },
        }},
        "ConfigurationSetName": CONFIGURATION_SET,
    }]
    assert [sql for sql, _ in applications.database.queries] == [DECISION_SQL, MARK_SQL]
    assert applications.queries(MARK_SQL) == [{"application_id": application_id}]
    assert logged(capsys) == [
        {"decision_email": "sent", "application_id": application_id, "message_id": "0100019a-message-1"}
    ]


@pytest.mark.parametrize(
    ("application_id", "outcome"),
    [(63, "already_emailed"), (64, "no_decision"), (999, "not_found")],
)
def test_an_application_that_needs_no_email_is_skipped(monkeypatch, ses, capsys, application_id, outcome):
    applications = Applications()

    assert run(monkeypatch, applications, record(application_id)) == {"batchItemFailures": []}
    assert ses.calls == []
    assert applications.queries(MARK_SQL) == []
    assert logged(capsys) == [{"decision_email": outcome, "application_id": application_id}]


def test_a_message_delivered_again_after_its_email_was_sent_sends_nothing(monkeypatch, ses, capsys):
    applications = Applications()
    run(monkeypatch, applications, record(61, "m-1"))
    result = run(monkeypatch, applications, record(61, "m-1"))

    assert result == {"batchItemFailures": []}
    assert len(ses.calls) == 1
    assert [line["decision_email"] for line in logged(capsys)] == ["sent", "already_emailed"]


def test_a_failed_send_is_reported_for_retry_and_logged_without_personal_details(monkeypatch, capsys):
    ses = FakeSes(error=rejected_by_ses())
    monkeypatch.setattr(send_decision_email, "_ses", ses)
    applications = Applications()

    assert run(monkeypatch, applications, record(62, "m-62")) == {"batchItemFailures": [{"itemIdentifier": "m-62"}]}
    assert len(ses.calls) == 1
    assert applications.queries(MARK_SQL) == []
    out = capsys.readouterr().out
    assert [json.loads(line) for line in out.splitlines()] == [{
        "decision_email": "failed", "application_id": 62, "error_type": "ClientError", "error_code": "MessageRejected",
    }]
    for private in (EMAIL, "nurul", "Private advice", "Junior Backend Developer", "Nexa Logistics"):
        assert private not in out


@pytest.mark.parametrize("error", [DatabaseStarting(), RuntimeError(f"connection reset for {EMAIL}")])
def test_a_database_error_is_reported_for_retry(monkeypatch, ses, capsys, error):
    applications = Applications(errors={DECISION_SQL: error})

    assert run(monkeypatch, applications, record(61, "m-61")) == {"batchItemFailures": [{"itemIdentifier": "m-61"}]}
    assert ses.calls == []
    assert logged(capsys) == [
        {"decision_email": "failed", "application_id": 61, "error_type": type(error).__name__}
    ]


def test_only_the_failed_message_of_a_batch_is_retried(monkeypatch, ses, capsys):
    applications = Applications()
    original = applications.answer

    def answer(sql, params):
        if sql == DECISION_SQL and params["application_id"] == 62:
            raise DatabaseStarting()
        return original(sql, params)

    applications.database.answer = answer
    result = run(monkeypatch, applications, record(61, "m-61"), record(62, "m-62"), record(63, "m-63"))

    assert result == {"batchItemFailures": [{"itemIdentifier": "m-62"}]}
    assert [call["Destination"] for call in ses.calls] == [{"ToAddresses": [EMAIL]}]
    assert [line["decision_email"] for line in logged(capsys)] == ["sent", "failed", "already_emailed"]


@pytest.mark.parametrize(
    "body",
    ["not json", "", "[]", "61", "{}", '{"application_id": "61"}', '{"application_id": true}',
     '{"application_id": 0}', '{"application_id": -4}', '{"application_id": 1.5}', '{"application_id": null}'],
)
def test_a_message_without_an_application_id_is_reported_without_a_query(monkeypatch, ses, capsys, body):
    applications = Applications()

    result = run(monkeypatch, applications, record(None, "m-bad", body=body))

    assert result == {"batchItemFailures": [{"itemIdentifier": "m-bad"}]}
    assert applications.database.queries == [] and ses.calls == []
    [line] = logged(capsys)
    assert line["decision_email"] == "failed" and line["application_id"] is None


def test_once_ses_accepts_a_failed_mark_never_sends_it_again(monkeypatch, ses, capsys):
    applications = Applications(errors={MARK_SQL: RuntimeError("database gone")})

    assert run(monkeypatch, applications, record(61, "m-61")) == {"batchItemFailures": []}
    assert len(ses.calls) == 1
    assert logged(capsys) == [
        {"decision_email": "sent", "application_id": 61, "message_id": "0100019a-message-1"},
        {"decision_email": "not_marked", "application_id": 61, "message_id": "0100019a-message-1",
         "error_type": "RuntimeError"},
    ]


def test_an_empty_event_reports_nothing(monkeypatch, ses):
    applications = Applications()
    assert run(monkeypatch, applications) == {"batchItemFailures": []}
    assert send_decision_email.handler({}, None) == {"batchItemFailures": []}


def test_the_logs_never_hold_the_address_reason_subject_or_email_text(monkeypatch, capsys):
    applications = Applications()
    run(monkeypatch, applications, record(61, "a"), record(62, "b"), record(63, "c"), record(64, "d"), record(9, "e"))
    monkeypatch.setattr(send_decision_email, "_ses", FakeSes(error=rejected_by_ses()))
    run(monkeypatch, Applications(), record(62, "f"))
    out = capsys.readouterr().out

    for private in (EMAIL, "Thank you for applying", "Private advice", "Update on your", "Hello,", "<html"):
        assert private not in out
    for line in out.splitlines():
        assert set(json.loads(line)) <= {"decision_email", "application_id", "message_id", "error_type", "error_code"}


def test_the_email_is_marked_only_if_it_is_not_marked_yet():
    assert " ".join(MARK_SQL.split()) == (
        "UPDATE applications SET decision_emailed_at = now() "
        "WHERE application_id = :application_id AND decision_emailed_at IS NULL"
    )


def test_the_application_query_reads_no_resume_score_or_rating():
    sql = " ".join(DECISION_SQL.split())
    tables = re.findall(r"\b(?:FROM|JOIN)\s+(\w+)", sql)
    assert tables == ["applications", "job_listings", "users", "users"]
    for word in ("resume", "match", "rating", "rated", "file_name", "full_name", "insight", "agent_runs"):
        assert word not in sql.lower()
    assert "WHERE a.application_id = :application_id" in sql
    assert "JOIN users candidate ON candidate.user_id = a.candidate_id" in sql
    assert "JOIN users recruiter ON recruiter.user_id = jl.recruiter_id" in sql


def test_the_sender_source_never_touches_resumes_scores_or_ratings():
    folder = FUNCTIONS_DIR / "send-decision-email"
    source = "\n".join(path.read_text(encoding="utf-8") for path in sorted(folder.glob("*.py")))
    for word in ("resumes", "match_score", "match_results", "rating", "file_name", "resume_links", "s3"):
        assert word not in source.lower()


def test_the_ses_client_is_sesv2_with_short_timeouts_and_is_made_once(monkeypatch):
    made = []

    def client(service, **options):
        made.append((service, options))
        return FakeSes()

    monkeypatch.setattr(send_decision_email, "_ses", None)
    monkeypatch.setattr(send_decision_email.boto3, "client", client)

    first = send_decision_email._client()
    assert send_decision_email._client() is first
    [(service, options)] = made
    assert service == "sesv2"
    config = options["config"]
    assert (config.connect_timeout, config.read_timeout) == (5, 10)
    assert config.retries == {"max_attempts": 3, "mode": "standard"}

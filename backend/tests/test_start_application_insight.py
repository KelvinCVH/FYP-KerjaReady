import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function
from kerjaready_shared import insight_runs

start_application_insight = load_function("start-application-insight")
LATEST_SQL = start_application_insight.LATEST
ROUTE = "POST /recruiter/applications/{application_id}/insight"
OTHER_USER_ID = "22222222-2222-2222-2222-222222222222"
GUIDANCE_FUNCTION = "kerjaready-run-guidance-agent"
NOT_FOUND = {"message": "We couldn't find this application."}
ALREADY_RUNNING = {"message": "The insight is already being written."}
ALREADY_WRITTEN = {"message": "This application already has an insight."}
STARTED = {"insight": {"status": "running"}}
WRITTEN = json.dumps({"sentences": [
    {"text": "The resume evidences SQL.", "evidenced_skills": ["SQL"], "not_evidenced_skills": []},
]})


class FakeLambda:
    def __init__(self, error=None):
        self.calls = []
        self.error = error

    def invoke(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return {"StatusCode": 202}


@pytest.fixture
def lambda_client(monkeypatch):
    client = FakeLambda()
    monkeypatch.setenv("GUIDANCE_FUNCTION_NAME", GUIDANCE_FUNCTION)
    monkeypatch.setattr(insight_runs, "_lambda", client)
    return client


def latest(status=None, output=None):
    return {
        "insight_status": status,
        "insight_model_id": "global.anthropic.claude-haiku-4-5-20251001-v1:0" if status else None,
        "insight_prompt_version": "insight-v1" if status else None,
        "insight_written_at": None,
        "insight_output": output,
    }


class Applications:
    def __init__(self, owner=USER_ID, run=None, created=True):
        self.owner = owner
        self.run = run or latest()
        self.created = created
        self.database = FakeDatabase(self.answer)

    def answer(self, sql, params):
        if sql == LATEST_SQL:
            return [self.run] if params["application_id"] == 61 and params["user_id"] == self.owner else []
        if sql == insight_runs.CLOSE_STALE:
            return []
        if sql == insight_runs.CREATE_RUN:
            return [{"run_id": 810}] if self.created else []
        if sql == insight_runs.FAIL_START:
            return []
        raise AssertionError(f"Unexpected query: {sql}")


def event(application_id="61", group="recruiter"):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    if group is None:
        del claims["cognito:groups"]
    result = {"routeKey": ROUTE, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}
    if application_id is not None:
        result["pathParameters"] = {"application_id": application_id}
    return result


def call(monkeypatch, applications, **options):
    monkeypatch.setattr(start_application_insight, "run_query", applications.database)
    monkeypatch.setattr(insight_runs, "run_query", applications.database)
    response = start_application_insight.handler(event(**options), None)
    return response["statusCode"], json.loads(response["body"])


def statements(applications):
    return [sql for sql, _ in applications.database.queries]


@pytest.mark.parametrize("run", [
    latest(),
    latest("failed"),
    latest("done", None),
    latest("done", "not json"),
], ids=["none", "failed", "done without output", "done with unreadable output"])
def test_an_application_without_an_insight_or_whose_last_one_failed_starts_one(monkeypatch, lambda_client, run):
    applications = Applications(run=run)
    status, body = call(monkeypatch, applications)

    assert status == 202 and body == STARTED
    assert applications.database.queries == [
        (LATEST_SQL, {"application_id": 61, "user_id": USER_ID}),
        (insight_runs.CLOSE_STALE, {"application_id": 61}),
        (insight_runs.CREATE_RUN, {"application_id": 61}),
    ]
    [invoke] = lambda_client.calls
    assert invoke["FunctionName"] == GUIDANCE_FUNCTION and invoke["InvocationType"] == "Event"
    assert json.loads(invoke["Payload"]) == {"run_id": 810, "output_type": "insight"}


def test_a_stale_run_reads_as_failed_and_is_closed_before_a_new_one_starts():
    sql = " ".join(insight_runs.CLOSE_STALE.split())
    assert sql.startswith("UPDATE agent_runs SET status = 'failed'")
    assert "WHERE application_id = :application_id AND output_type = 'insight'" in sql
    assert "(status = 'running' AND created_at < NOW() - make_interval(secs => 360))" in sql
    assert "THEN 'failed' ELSE status END AS status" in insight_runs.LATEST_INSIGHT


@pytest.mark.parametrize(("run", "message"), [
    (latest("running"), ALREADY_RUNNING),
    (latest("done", WRITTEN), ALREADY_WRITTEN),
])
def test_a_running_or_written_insight_gives_409_without_starting_another(monkeypatch, lambda_client, run, message):
    applications = Applications(run=run)
    status, body = call(monkeypatch, applications)

    assert (status, body) == (409, message)
    assert statements(applications) == [LATEST_SQL]
    assert lambda_client.calls == []


def test_a_run_started_by_someone_else_meanwhile_gives_409_without_invoking(monkeypatch, lambda_client):
    applications = Applications(created=False)
    status, body = call(monkeypatch, applications)

    assert (status, body) == (409, ALREADY_RUNNING)
    assert lambda_client.calls == []


def test_a_run_whose_agent_cannot_be_started_is_marked_failed(monkeypatch):
    client = FakeLambda(error=RuntimeError("throttled"))
    monkeypatch.setenv("GUIDANCE_FUNCTION_NAME", GUIDANCE_FUNCTION)
    monkeypatch.setattr(insight_runs, "_lambda", client)
    applications = Applications()
    status, body = call(monkeypatch, applications)

    assert (status, body) == (500, {"message": "Something went wrong. Try again."})
    assert applications.database.queries[-1] == (insight_runs.FAIL_START, {"run_id": 810})


@pytest.mark.parametrize("owner", [OTHER_USER_ID, None])
def test_another_recruiters_or_an_unknown_application_gives_404(monkeypatch, lambda_client, owner):
    applications = Applications(owner=owner)
    status, body = call(monkeypatch, applications)

    assert (status, body) == (404, NOT_FOUND)
    assert statements(applications) == [LATEST_SQL]
    assert lambda_client.calls == []


@pytest.mark.parametrize("application_id", ["abc", "0", "-1", "1.5", "01", "1" * 19, "", None])
def test_an_invalid_id_gives_404_without_a_query(monkeypatch, lambda_client, application_id):
    applications = Applications()
    status, body = call(monkeypatch, applications, application_id=application_id)

    assert (status, body) == (404, NOT_FOUND)
    assert applications.database.queries == []


@pytest.mark.parametrize("group", ["candidate", None])
def test_only_a_recruiter_can_start_an_insight(monkeypatch, lambda_client, group):
    applications = Applications()
    status, body = call(monkeypatch, applications, group=group)

    assert (status, body) == (403, {"message": "You don't have access to this."})
    assert applications.database.queries == []
    assert lambda_client.calls == []


def test_only_the_owners_application_and_its_insight_runs_are_read():
    sql = " ".join(LATEST_SQL.split())
    assert "WHERE a.application_id = :application_id AND jl.recruiter_id = CAST(:user_id AS uuid)" in sql
    assert "JOIN resumes res ON res.resume_id = a.resume_id AND res.candidate_id = a.candidate_id" in sql
    assert "WHERE agent_runs.application_id = a.application_id AND output_type = 'insight'" in sql
    assert "ORDER BY created_at DESC, run_id DESC LIMIT 1" in sql


def test_the_response_holds_only_the_new_status(monkeypatch, lambda_client):
    _, body = call(monkeypatch, Applications())
    assert set(body) == {"insight"} and set(body["insight"]) == {"status"}


def test_nothing_is_logged_when_a_run_starts_or_is_refused(monkeypatch, lambda_client, capsys):
    call(monkeypatch, Applications())
    call(monkeypatch, Applications(run=latest("running")))
    call(monkeypatch, Applications(owner=OTHER_USER_ID))
    assert capsys.readouterr().out == ""

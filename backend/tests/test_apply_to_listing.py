import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function
from kerjaready_shared import insight_runs, match_scores

apply_to_listing = load_function("apply-to-listing")
ROUTE = "POST /candidate/listings/{listing_id}/apply"
NO_LONGER_AVAILABLE = {"message": "This listing is no longer available."}
ALREADY_APPLIED = {"message": "You have already applied to this job."}
NO_ASSESSED_RESUME = {"message": "Upload your resume and wait for its assessment before you apply."}
RESUME_ROW = {"resume_id": 331, "file_name": "Nurul_Aina_Resume_v3.pdf", "assessed_at": "2026-11-17T08:12:00Z"}
APPLIED_AT = "2026-12-04T03:15:00Z"
OTHER_USER_ID = "22222222-2222-2222-2222-222222222222"
GUIDANCE_FUNCTION = "kerjaready-run-guidance-agent"


class FakeLambda:
    def __init__(self, error=None):
        self.calls = []
        self.error = error

    def invoke(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return {"StatusCode": 202}


@pytest.fixture(autouse=True)
def lambda_client(monkeypatch):
    client = FakeLambda()
    monkeypatch.setenv("GUIDANCE_FUNCTION_NAME", GUIDANCE_FUNCTION)
    monkeypatch.setattr(insight_runs, "_lambda", client)
    return client


class Applications:
    def __init__(self, listings=None, resume=RESUME_ROW, applied=(), run_error=None, run_running=False):
        self.listings = listings if listings is not None else {12: "open", 13: "closed"}
        self.resume = resume
        self.applied = {pair: 40 + index for index, pair in enumerate(applied, start=1)}
        self.run_error = run_error
        self.run_running = run_running
        self.runs = []
        self.failed_runs = []
        self.database = FakeDatabase(self.answer)

    def answer(self, sql, params):
        if sql == match_scores.LATEST_ASSESSED_RESUME:
            return [self.resume] if self.resume else []
        if sql == apply_to_listing.APPLY:
            pair = (params["user_id"], params["listing_id"])
            if self.listings.get(params["listing_id"]) != "open" or pair in self.applied:
                return []
            self.applied[pair] = 40 + len(self.applied) + 1
            return [{"application_id": self.applied[pair], "applied_at": APPLIED_AT}]
        if sql == apply_to_listing.OWN_APPLICATION:
            pair = (params["user_id"], params["listing_id"])
            return [{"application_id": self.applied[pair]}] if pair in self.applied else []
        if sql == insight_runs.CREATE_RUN:
            if self.run_error:
                raise self.run_error
            if self.run_running:
                return []
            self.runs.append(params["application_id"])
            return [{"run_id": 700 + len(self.runs)}]
        if sql == insight_runs.FAIL_START:
            self.failed_runs.append(params["run_id"])
            return []
        raise AssertionError(f"Unexpected query: {sql}")


def event(listing_id="12", group="candidate", path=True, body=None, query=None):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    result = {"routeKey": ROUTE, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}
    if path:
        result["pathParameters"] = {"listing_id": listing_id}
    if body is not None:
        result["body"] = json.dumps(body)
    if query is not None:
        result["queryStringParameters"] = query
    return result


def call(monkeypatch, applications, **options):
    monkeypatch.setattr(apply_to_listing, "run_query", applications.database)
    monkeypatch.setattr(apply_to_listing.match_scores, "run_query", applications.database)
    monkeypatch.setattr(insight_runs, "run_query", applications.database)
    response = apply_to_listing.handler(event(**options), None)
    return response["statusCode"], json.loads(response["body"])


def test_applying_saves_the_application_and_returns_its_id_and_time(monkeypatch):
    applications = Applications()
    status, body = call(monkeypatch, applications)

    assert status == 201
    assert body == {"application_id": 41, "applied_at": APPLIED_AT}
    assert applications.applied == {(USER_ID, 12): 41}


def test_applying_takes_the_lookup_one_insert_then_creates_the_insight_run(monkeypatch):
    applications = Applications()
    call(monkeypatch, applications)

    assert applications.database.queries == [
        (match_scores.LATEST_ASSESSED_RESUME, {"user_id": USER_ID}),
        (apply_to_listing.APPLY, {"listing_id": 12, "user_id": USER_ID, "resume_id": 331}),
        (insight_runs.CREATE_RUN, {"application_id": 41}),
    ]


def test_the_latest_assessed_resume_is_sent_whatever_the_request_says(monkeypatch):
    applications = Applications()
    call(
        monkeypatch,
        applications,
        body={"resume_id": 999, "user_id": OTHER_USER_ID},
        query={"resume_id": "999", "user_id": OTHER_USER_ID},
    )

    lookup, insert, _ = applications.database.queries
    assert lookup[1] == {"user_id": USER_ID}
    assert insert[1]["resume_id"] == 331
    assert insert[1]["user_id"] == USER_ID


def test_another_candidates_application_does_not_block_this_one(monkeypatch):
    applications = Applications(applied=[(OTHER_USER_ID, 12)])
    status, _ = call(monkeypatch, applications)

    assert status == 201
    assert set(applications.applied) == {(OTHER_USER_ID, 12), (USER_ID, 12)}


@pytest.mark.parametrize("listing_id", ["13", "99"])
def test_a_closed_or_missing_listing_gives_404_and_saves_nothing(monkeypatch, listing_id):
    applications = Applications()
    status, body = call(monkeypatch, applications, listing_id=listing_id)

    assert status == 404 and body == NO_LONGER_AVAILABLE
    assert applications.applied == {}
    assert [sql for sql, _ in applications.database.queries] == [
        match_scores.LATEST_ASSESSED_RESUME,
        apply_to_listing.APPLY,
        apply_to_listing.OWN_APPLICATION,
    ]


def test_closed_and_missing_give_the_identical_response(monkeypatch):
    closed = call(monkeypatch, Applications(), listing_id="13")
    missing = call(monkeypatch, Applications(), listing_id="99")
    assert closed == missing


def test_applying_twice_gives_409_and_keeps_one_application(monkeypatch):
    applications = Applications()
    first = call(monkeypatch, applications)
    second = call(monkeypatch, applications)

    assert first[0] == 201
    assert second == (409, ALREADY_APPLIED)
    assert applications.applied == {(USER_ID, 12): 41}


def test_the_duplicate_check_is_for_the_callers_own_application(monkeypatch):
    applications = Applications(applied=[(USER_ID, 12)])
    call(monkeypatch, applications)

    assert applications.database.queries[-1] == (
        apply_to_listing.OWN_APPLICATION,
        {"listing_id": 12, "user_id": USER_ID},
    )


def test_a_closed_listing_already_applied_to_gives_409(monkeypatch):
    applications = Applications(listings={12: "closed"}, applied=[(USER_ID, 12)])
    assert call(monkeypatch, applications) == (409, ALREADY_APPLIED)


def test_without_an_assessed_resume_applying_gives_409_without_an_insert(monkeypatch):
    applications = Applications(resume=None)
    status, body = call(monkeypatch, applications)

    assert status == 409 and body == NO_ASSESSED_RESUME
    assert [sql for sql, _ in applications.database.queries] == [match_scores.LATEST_ASSESSED_RESUME]
    assert applications.applied == {}


@pytest.mark.parametrize("listing_id", ["abc", "0", "-3", "1.5", "1e3", "", "007", "1" * 19, None])
def test_an_invalid_id_gives_404_without_a_query(monkeypatch, listing_id):
    applications = Applications()
    status, body = call(monkeypatch, applications, listing_id=listing_id)

    assert status == 404 and body == NO_LONGER_AVAILABLE
    assert applications.database.queries == []


def test_no_path_parameters_gives_404_without_a_query(monkeypatch):
    applications = Applications()
    status, _ = call(monkeypatch, applications, path=False)
    assert status == 404 and applications.database.queries == []


def test_a_recruiter_cannot_apply(monkeypatch):
    applications = Applications()
    status, _ = call(monkeypatch, applications, group="recruiter")
    assert status == 403 and applications.database.queries == []


def test_the_insert_only_takes_an_open_listing_once_per_candidate():
    sql = apply_to_listing.APPLY
    assert "INSERT INTO applications (listing_id, resume_id, candidate_id)" in sql
    assert "SELECT jl.listing_id, :resume_id, CAST(:user_id AS uuid)" in sql
    assert "FROM job_listings jl" in sql
    assert "WHERE jl.listing_id = :listing_id AND jl.status = 'open'" in sql
    assert "ON CONFLICT (candidate_id, listing_id) DO NOTHING" in sql
    assert "RETURNING application_id" in sql


def test_the_duplicate_check_reads_only_the_callers_application():
    sql = apply_to_listing.OWN_APPLICATION
    assert "FROM applications" in sql
    assert "candidate_id = CAST(:user_id AS uuid) AND listing_id = :listing_id" in sql


def test_no_match_score_is_stored():
    for sql in (apply_to_listing.APPLY, apply_to_listing.OWN_APPLICATION):
        for other in ("match_results", "percent", "resume_skills"):
            assert other not in sql


def test_no_resume_id_is_returned(monkeypatch):
    _, body = call(monkeypatch, Applications())
    assert set(body) == {"application_id", "applied_at"}
    assert "331" not in json.dumps(body)


def test_nothing_is_logged(monkeypatch, capsys):
    applications = Applications()
    call(monkeypatch, applications)
    call(monkeypatch, applications)
    call(monkeypatch, applications, listing_id="13")
    call(monkeypatch, Applications(resume=None))
    call(monkeypatch, Applications(), listing_id="abc", body={"resume_id": 999})
    assert capsys.readouterr().out == ""


def test_a_new_application_starts_its_insight_in_the_background(monkeypatch, lambda_client):
    applications = Applications()
    status, body = call(monkeypatch, applications)

    assert status == 201 and body == {"application_id": 41, "applied_at": APPLIED_AT}
    assert applications.runs == [41]
    [invoke] = lambda_client.calls
    assert invoke["FunctionName"] == GUIDANCE_FUNCTION and invoke["InvocationType"] == "Event"
    assert json.loads(invoke["Payload"]) == {"run_id": 701, "output_type": "insight"}


@pytest.mark.parametrize("options", [
    {"listing_id": "13"},
    {"listing_id": "99"},
    {"listing_id": "abc"},
    {"group": "recruiter"},
])
def test_no_insight_run_starts_when_nothing_is_applied_for(monkeypatch, lambda_client, options):
    applications = Applications()
    call(monkeypatch, applications, **options)

    assert applications.runs == [] and lambda_client.calls == []


def test_no_insight_run_starts_on_a_second_application_or_without_a_resume(monkeypatch, lambda_client):
    applications = Applications(applied=[(USER_ID, 12)])
    call(monkeypatch, applications)
    call(monkeypatch, Applications(resume=None))

    assert applications.runs == [] and lambda_client.calls == []


def test_applying_still_succeeds_when_the_insight_run_cannot_be_created(monkeypatch, lambda_client, capsys):
    applications = Applications(run_error=RuntimeError("Nurul Aina nurul.aina@example.com Nurul_Aina_Resume_v3.pdf"))
    status, body = call(monkeypatch, applications)

    assert status == 201 and body == {"application_id": 41, "applied_at": APPLIED_AT}
    assert lambda_client.calls == []
    assert json.loads(capsys.readouterr().out) == {
        "insight_run": "not_started", "application_id": 41, "error_type": "RuntimeError"
    }


def test_a_run_whose_agent_cannot_be_started_is_marked_failed_and_applying_still_succeeds(monkeypatch, capsys):
    client = FakeLambda(error=RuntimeError("throttled for nurul.aina@example.com"))
    monkeypatch.setattr(insight_runs, "_lambda", client)
    applications = Applications()
    status, body = call(monkeypatch, applications)

    assert status == 201 and body == {"application_id": 41, "applied_at": APPLIED_AT}
    assert len(client.calls) == 1
    assert applications.failed_runs == [701]
    assert "could not be started" in insight_runs.FAIL_START and "status = 'failed'" in insight_runs.FAIL_START
    assert json.loads(capsys.readouterr().out) == {
        "insight_run": "not_started", "application_id": 41, "error_type": "RuntimeError"
    }


def test_a_run_that_cannot_be_marked_failed_still_lets_the_application_through(monkeypatch, capsys):
    monkeypatch.setattr(insight_runs, "_lambda", FakeLambda(error=RuntimeError("throttled")))
    applications = Applications()
    original = applications.answer

    def answer(sql, params):
        if sql == insight_runs.FAIL_START:
            raise RuntimeError("database gone")
        return original(sql, params)

    applications.database.answer = answer
    status, _ = call(monkeypatch, applications)

    assert status == 201
    assert json.loads(capsys.readouterr().out)["error_type"] == "RuntimeError"


def test_an_insight_run_already_running_is_not_started_twice(monkeypatch, lambda_client, capsys):
    applications = Applications(run_running=True)
    status, _ = call(monkeypatch, applications)

    assert status == 201
    assert lambda_client.calls == []
    assert capsys.readouterr().out == ""


def test_the_insight_run_is_created_for_this_application_without_a_model():
    sql = " ".join(insight_runs.CREATE_RUN.split())
    assert "INSERT INTO agent_runs (candidate_id, resume_id, role_id, application_id, output_type)" in sql
    assert "SELECT a.candidate_id, a.resume_id, jl.role_id, a.application_id, 'insight'" in sql
    assert "JOIN job_listings jl ON jl.listing_id = a.listing_id" in sql
    assert "WHERE a.application_id = :application_id" in sql
    assert "ON CONFLICT DO NOTHING RETURNING run_id" in sql
    assert "model_id" not in sql and "prompt_version" not in sql

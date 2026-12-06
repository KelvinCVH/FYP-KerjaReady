import json
import re

from conftest import FUNCTIONS_DIR, USER_ID, FakeDatabase, load_function
from kerjaready_shared import roadmap_runs

AGENT_RUN_FUNCTIONS = {
    "run-guidance-agent": "agent",
    "start-roadmap": "candidate",
    "get-roadmap": "candidate",
    "set-skill-done": "candidate",
    "apply-to-listing": "candidate",
    "list-recruiter-applications": "recruiter",
    "start-application-insight": "recruiter",
}
TOUCHES_AGENT_RUNS = re.compile(r"agent_runs|insight|roadmap_runs", re.IGNORECASE)


def source(folder):
    return "\n".join(path.read_text(encoding="utf-8") for path in sorted((FUNCTIONS_DIR / folder).glob("*.py")))


def test_only_known_functions_touch_agent_runs_or_insights():
    found = {
        folder.name
        for folder in FUNCTIONS_DIR.iterdir()
        if folder.is_dir() and TOUCHES_AGENT_RUNS.search(source(folder.name))
    }
    assert found == set(AGENT_RUN_FUNCTIONS)


def test_no_candidate_function_reads_an_insight():
    for folder, audience in AGENT_RUN_FUNCTIONS.items():
        if audience != "candidate":
            continue
        uses = re.findall(r"insight_runs\.(\w+)", source(folder))
        if folder == "apply-to-listing":
            assert uses == ["start_quietly"]
        else:
            assert uses == [] and "insight" not in source(folder).lower()


def test_every_agent_run_a_candidate_function_reads_is_a_roadmap():
    reads = [
        value
        for module in (roadmap_runs, load_function("start-roadmap"))
        for value in vars(module).values()
        if isinstance(value, str) and "FROM agent_runs" in value
    ]
    assert reads
    for sql in reads:
        assert "output_type = 'roadmap'" in sql


def test_starting_an_insight_returns_nothing_about_it_to_the_candidate():
    apply_source = source("apply-to-listing")
    returned = 'return 201, {"application_id": rows[0]["application_id"], "applied_at": rows[0]["applied_at"]}'
    assert returned in apply_source


def test_the_candidates_applications_never_carry_an_insight(monkeypatch):
    list_applications = load_function("list-applications")
    row = {
        "listing_id": 12, "title": "Junior Backend Developer", "company_name": "Acme",
        "role_title": "Backend Developer", "listing_status": "open", "applied_at": "2026-12-02T06:30:00Z",
        "status": "submitted", "decided_at": None,
        "decision_reason": None, "resume_id": 331, "file_name": "Resume.pdf",
        "insight_status": "done", "insight_output": json.dumps({"sentences": [{"text": "Private insight."}]}),
    }
    monkeypatch.setattr(list_applications, "run_query", FakeDatabase(lambda sql, params: [row]))
    claims = {"sub": USER_ID, "cognito:groups": "[candidate]"}
    event = {"routeKey": "GET /candidate/applications",
             "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}
    body = json.loads(list_applications.handler(event, None)["body"])

    assert "insight" not in json.dumps(body).lower()
    assert "agent_runs" not in list_applications.APPLICATIONS

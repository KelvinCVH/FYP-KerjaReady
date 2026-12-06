import json
import re

import pytest

from conftest import USER_ID, FakeDatabase, load_function
from kerjaready_shared import insight_runs

list_recruiter_applications = load_function("list-recruiter-applications")
LISTINGS_SQL = list_recruiter_applications.LISTINGS
APPLICANTS_SQL = list_recruiter_applications.APPLICANTS
ROUTE = "GET /recruiter/applications"
OTHER_USER_ID = "22222222-2222-2222-2222-222222222222"
LISTING_FIELDS = {
    "listing_id",
    "title",
    "role_title",
    "location",
    "employment_type",
    "status",
    "posted_at",
    "applicants",
}
APPLICANT_FIELDS = {
    "application_id",
    "candidate_name",
    "candidate_email",
    "applied_at",
    "status",
    "decided_at",
    "match",
    "resume_file_name",
    "insight",
    "skills_matched_at",
}
MATCHED_AT = "2026-11-17T08:12:00Z"
MODEL_ID = "global.anthropic.claude-haiku-4-5-20251001-v1:0"
SENTENCES = [
    {
        "text": "The resume evidences REST APIs and Docker through a campus food ordering API.",
        "evidenced_skills": ["REST APIs", "Docker"],
        "not_evidenced_skills": [],
    },
    {
        "text": "The resume does not evidence CI/CD or Cloud Computing.",
        "evidenced_skills": [],
        "not_evidenced_skills": ["CI/CD", "Cloud Computing"],
    },
]

LISTING_ROWS = [
    {
        "listing_id": 12,
        "title": "Junior Backend Developer",
        "role_title": "Backend Developer",
        "location": "Selangor",
        "employment_type": "full_time",
        "status": "open",
        "posted_at": "2026-12-02T01:00:00Z",
    },
    {
        "listing_id": 9,
        "title": "Data Analyst Intern",
        "role_title": "Data Analyst",
        "location": "Kuala Lumpur",
        "employment_type": "internship",
        "status": "open",
        "posted_at": "2026-11-28T02:00:00Z",
    },
    {
        "listing_id": 7,
        "title": "Graduate Cloud Engineer",
        "role_title": "Cloud Engineer",
        "location": "Remote",
        "employment_type": "full_time",
        "status": "open",
        "posted_at": "2026-11-20T03:00:00Z",
    },
    {
        "listing_id": 4,
        "title": "QA Engineer",
        "role_title": "QA / Software Tester",
        "location": "Penang",
        "employment_type": "contract",
        "status": "closed",
        "posted_at": "2026-11-03T04:00:00Z",
    },
]


def applicant_row(application_id, listing_id, name, email, applied_at, file_name, evidenced, required, **extra):
    return {
        "application_id": application_id,
        "listing_id": listing_id,
        "candidate_name": name,
        "candidate_email": email,
        "applied_at": applied_at,
        "status": "submitted",
        "decided_at": None,
        "resume_file_name": file_name,
        "required_count": required,
        "evidenced_count": evidenced,
        "skills_matched_at": MATCHED_AT,
        "insight_status": None,
        "insight_model_id": None,
        "insight_prompt_version": None,
        "insight_written_at": None,
        "insight_output": None,
        **extra,
    }


def insight_columns(status, output=None, written_at=None):
    return {
        "insight_status": status,
        "insight_model_id": MODEL_ID,
        "insight_prompt_version": "insight-v1",
        "insight_written_at": written_at,
        "insight_output": output,
    }


APPLICANT_ROWS = [
    applicant_row(51, 4, "Lim Mei Ling", "meiling.lim@example.com", "2026-11-05T03:00:00Z", "LimMeiLing_Resume.pdf", 7, 10),
    applicant_row(
        58, 9, "Muhammad Hafiz bin Azman", "hafiz.azman@example.com", "2026-11-29T04:00:00Z", "Hafiz_Azman_CV.pdf", 8, 12
    ),
    applicant_row(59, 9, "Chong Kai Xin", "kaixin.chong@example.com", "2026-11-30T02:15:00Z", "ChongKaiXin_Resume.pdf", 5, 12),
    applicant_row(
        61, 12, "Nurul Aina binti Rahman", "nurul.aina@example.com", "2026-12-02T06:30:00Z", "Nurul_Aina_Resume_v3.pdf", 10, 14
    ),
    applicant_row(
        62,
        12,
        "Tan Wei Jie",
        "weijie.tan@example.com",
        "2026-12-03T01:20:00Z",
        "TanWeiJie_CV.pdf",
        12,
        14,
        status="accepted",
        decided_at="2026-12-04T02:00:00Z",
    ),
    applicant_row(
        63,
        12,
        "Arun Kumar a/l Subramaniam",
        "arun.kumar@example.com",
        "2026-12-03T05:40:00Z",
        "Arun_Kumar_Resume.pdf",
        6,
        14,
        status="rejected",
        decided_at="2026-12-04T03:00:00Z",
    ),
    applicant_row(
        64, 12, "Siti Hajar binti Ismail", "siti.hajar@example.com", "2026-12-04T01:10:00Z", "SitiHajar_Resume_2026.pdf", 9, 14
    ),
]


def applicant(application_id, name, email, applied_at, file_name, percent, evidenced, required, **extra):
    return {
        "application_id": application_id,
        "candidate_name": name,
        "candidate_email": email,
        "applied_at": applied_at,
        "status": "submitted",
        "decided_at": None,
        "match": {"percent": percent, "evidenced_count": evidenced, "required_count": required},
        "resume_file_name": file_name,
        "insight": {"status": "none"},
        "skills_matched_at": MATCHED_AT,
        **extra,
    }


LISTINGS = [
    {
        **LISTING_ROWS[0],
        "applicants": [
            applicant(
                61, "Nurul Aina binti Rahman", "nurul.aina@example.com", "2026-12-02T06:30:00Z",
                "Nurul_Aina_Resume_v3.pdf", 71, 10, 14,
            ),
            applicant(
                62, "Tan Wei Jie", "weijie.tan@example.com", "2026-12-03T01:20:00Z", "TanWeiJie_CV.pdf", 86, 12, 14,
                status="accepted", decided_at="2026-12-04T02:00:00Z",
            ),
            applicant(
                63, "Arun Kumar a/l Subramaniam", "arun.kumar@example.com", "2026-12-03T05:40:00Z",
                "Arun_Kumar_Resume.pdf", 43, 6, 14, status="rejected", decided_at="2026-12-04T03:00:00Z",
            ),
            applicant(
                64, "Siti Hajar binti Ismail", "siti.hajar@example.com", "2026-12-04T01:10:00Z",
                "SitiHajar_Resume_2026.pdf", 64, 9, 14,
            ),
        ],
    },
    {
        **LISTING_ROWS[1],
        "applicants": [
            applicant(
                58, "Muhammad Hafiz bin Azman", "hafiz.azman@example.com", "2026-11-29T04:00:00Z",
                "Hafiz_Azman_CV.pdf", 67, 8, 12,
            ),
            applicant(
                59, "Chong Kai Xin", "kaixin.chong@example.com", "2026-11-30T02:15:00Z", "ChongKaiXin_Resume.pdf",
                42, 5, 12,
            ),
        ],
    },
    {**LISTING_ROWS[2], "applicants": []},
    {
        **LISTING_ROWS[3],
        "applicants": [
            applicant(
                51, "Lim Mei Ling", "meiling.lim@example.com", "2026-11-05T03:00:00Z", "LimMeiLing_Resume.pdf",
                70, 7, 10,
            ),
        ],
    },
]

OTHER_LISTING = {**LISTING_ROWS[0], "listing_id": 30, "title": "Cloud Support Intern"}
OTHER_APPLICANT = applicant_row(
    70, 30, "Someone Else", "someone.else@example.com", "2026-12-01T00:00:00Z", "Someone_Else.pdf", 1, 2
)


class Recruiters:
    def __init__(self, listings=None, applicants=None):
        self.listings = (
            listings if listings is not None else [(USER_ID, row) for row in LISTING_ROWS] + [(OTHER_USER_ID, OTHER_LISTING)]
        )
        self.applicants = (
            applicants
            if applicants is not None
            else [(USER_ID, row) for row in APPLICANT_ROWS] + [(OTHER_USER_ID, OTHER_APPLICANT)]
        )
        self.database = FakeDatabase(self.answer)

    def answer(self, sql, params):
        if sql == LISTINGS_SQL:
            return [row for recruiter_id, row in self.listings if recruiter_id == params["user_id"]]
        if sql == APPLICANTS_SQL:
            return [row for recruiter_id, row in self.applicants if recruiter_id == params["user_id"]]
        raise AssertionError(f"Unexpected query: {sql}")


def event(group="recruiter", query=None, body=None):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    result = {"routeKey": ROUTE, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}
    if group is None:
        del claims["cognito:groups"]
    if query is not None:
        result["queryStringParameters"] = query
    if body is not None:
        result["body"] = json.dumps(body)
    return result


def call(monkeypatch, recruiters, **options):
    monkeypatch.setattr(list_recruiter_applications, "run_query", recruiters.database)
    response = list_recruiter_applications.handler(event(**options), None)
    return response["statusCode"], json.loads(response["body"])


def one_applicant(**changes):
    return Recruiters([(USER_ID, LISTING_ROWS[0])], [(USER_ID, {**APPLICANT_ROWS[3], **changes})])


def select_list(sql, table):
    return sql.split(f"FROM {table}", 1)[0]


def test_listings_come_back_with_their_applicants_and_every_field(monkeypatch):
    status, body = call(monkeypatch, Recruiters())

    assert status == 200
    assert body == {"listings": LISTINGS}


def test_the_list_takes_two_queries_for_the_caller(monkeypatch):
    recruiters = Recruiters()
    call(monkeypatch, recruiters)

    assert recruiters.database.queries == [(LISTINGS_SQL, {"user_id": USER_ID}), (APPLICANTS_SQL, {"user_id": USER_ID})]


def test_the_query_count_does_not_grow_with_listings_or_applicants(monkeypatch):
    listings = [(USER_ID, {**LISTING_ROWS[0], "listing_id": number}) for number in range(1, 41)]
    applicants = [
        (USER_ID, {**APPLICANT_ROWS[3], "application_id": 100 + number, "listing_id": 1 + number % 40})
        for number in range(200)
    ]
    recruiters = Recruiters(listings, applicants)
    _, body = call(monkeypatch, recruiters)

    assert len(recruiters.database.queries) == 2
    assert sum(len(listing["applicants"]) for listing in body["listings"]) == 200


def test_a_recruiter_with_no_listings_gets_an_empty_list_from_one_query(monkeypatch):
    recruiters = Recruiters([(OTHER_USER_ID, OTHER_LISTING)], [(OTHER_USER_ID, OTHER_APPLICANT)])
    status, body = call(monkeypatch, recruiters)

    assert status == 200 and body == {"listings": []}
    assert recruiters.database.queries == [(LISTINGS_SQL, {"user_id": USER_ID})]


def test_another_recruiters_listings_and_applicants_never_come_back(monkeypatch):
    other = {"user_id": OTHER_USER_ID, "listing_id": "30"}
    _, body = call(monkeypatch, Recruiters(), query=other, body=other)

    assert [listing["listing_id"] for listing in body["listings"]] == [12, 9, 7, 4]
    text = json.dumps(body)
    assert "Someone Else" not in text and "Someone_Else.pdf" not in text and "Cloud Support Intern" not in text


def test_only_the_callers_listings_and_applicants_are_read():
    assert "WHERE jl.recruiter_id = CAST(:user_id AS uuid)\nORDER BY" in LISTINGS_SQL
    assert "WHERE jl.recruiter_id = CAST(:user_id AS uuid)\nORDER BY" in APPLICANTS_SQL


def test_listings_are_newest_first_and_applicants_earliest_first():
    assert "ORDER BY jl.created_at DESC, jl.listing_id DESC" in LISTINGS_SQL
    assert "ORDER BY a.applied_at ASC, a.application_id ASC" in APPLICANTS_SQL


def test_applicants_keep_the_query_order_within_each_listing(monkeypatch):
    rows = [APPLICANT_ROWS[6], APPLICANT_ROWS[2], APPLICANT_ROWS[4], APPLICANT_ROWS[1], APPLICANT_ROWS[3]]
    _, body = call(monkeypatch, Recruiters(applicants=[(USER_ID, row) for row in rows]))

    order = {listing["listing_id"]: [item["application_id"] for item in listing["applicants"]] for listing in body["listings"]}
    assert order == {12: [64, 62, 61], 9: [59, 58], 7: [], 4: []}


def test_closed_listings_and_listings_without_applicants_are_kept(monkeypatch):
    _, body = call(monkeypatch, Recruiters(applicants=[]))

    assert [(listing["listing_id"], listing["status"]) for listing in body["listings"]] == [
        (12, "open"),
        (9, "open"),
        (7, "open"),
        (4, "closed"),
    ]
    assert all(listing["applicants"] == [] for listing in body["listings"])
    for sql in (LISTINGS_SQL, APPLICANTS_SQL):
        assert "'open'" not in sql and "jl.status =" not in sql


def test_the_match_is_scored_against_the_submitted_resume_not_the_latest():
    assert "LEFT JOIN resume_skills rs ON rs.resume_id = a.resume_id AND rs.skill_id = ls.skill_id" in APPLICANTS_SQL
    assert "WHERE ls.listing_id = a.listing_id" in APPLICANTS_SQL
    assert ":resume_id" not in APPLICANTS_SQL and "LIMIT" not in APPLICANTS_SQL.replace(insight_runs.LATEST_INSIGHT, "")
    assert not hasattr(list_recruiter_applications, "latest_assessed_resume")


def test_the_submitted_resume_must_belong_to_the_applicant():
    assert "JOIN resumes res ON res.resume_id = a.resume_id AND res.candidate_id = a.candidate_id" in APPLICANTS_SQL
    assert "JOIN users u ON u.user_id = a.candidate_id" in APPLICANTS_SQL


@pytest.mark.parametrize(
    ("evidenced", "required", "percent"), [(0, 0, 0), (0, 5, 0), (1, 3, 33), (2, 3, 67), (5, 5, 100), (10, 14, 71)]
)
def test_the_skill_counts_become_a_match_score(monkeypatch, evidenced, required, percent):
    _, body = call(monkeypatch, one_applicant(evidenced_count=evidenced, required_count=required))

    [item] = body["listings"][0]["applicants"]
    assert item["match"] == {"percent": percent, "evidenced_count": evidenced, "required_count": required}


def test_a_submitted_application_has_no_decided_at_even_if_the_row_holds_one(monkeypatch):
    _, body = call(monkeypatch, one_applicant(decided_at="2026-12-04T06:00:00Z"))

    [item] = body["listings"][0]["applicants"]
    assert item["status"] == "submitted" and item["decided_at"] is None


def test_a_decision_without_a_decided_at_column_still_returns_null(monkeypatch):
    row = {key: value for key, value in APPLICANT_ROWS[4].items() if key != "decided_at"}
    _, body = call(monkeypatch, Recruiters([(USER_ID, LISTING_ROWS[0])], [(USER_ID, row)]))
    assert body["listings"][0]["applicants"][0]["decided_at"] is None


def test_each_listing_and_applicant_carries_only_its_own_fields(monkeypatch):
    extra = {
        "decision_reason": "Private reason.",
        "resume_id": 331,
        "s3_key": "resumes/u/331.pdf",
        "candidate_id": OTHER_USER_ID,
        "recruiter_id": USER_ID,
        "a1_rating": 2,
    }
    listing = {**LISTING_ROWS[0], "recruiter_id": USER_ID, "description": "Private."}
    recruiters = Recruiters([(USER_ID, listing)], [(USER_ID, {**APPLICANT_ROWS[4], **extra})])
    _, body = call(monkeypatch, recruiters)

    [item] = body["listings"]
    assert set(item) == LISTING_FIELDS
    assert set(item["applicants"][0]) == APPLICANT_FIELDS
    assert set(item["applicants"][0]["match"]) == {"percent", "evidenced_count", "required_count"}
    text = json.dumps(body)
    for value in ("Private reason.", "resumes/u/331.pdf", OTHER_USER_ID, USER_ID, "331", "Private."):
        assert value not in text


def test_no_reasons_ids_keys_or_ratings_are_read():
    applicants = select_list(APPLICANTS_SQL, "applications")
    for column in ("decision_reason", "resume_id", "s3_key", "candidate_id", "recruiter_id", "user_id"):
        assert column not in applicants
    assert "recruiter_id" not in select_list(LISTINGS_SQL, "job_listings")
    for sql in (LISTINGS_SQL, APPLICANTS_SQL):
        assert "decision_reason" not in sql and "s3_key" not in sql
        assert re.search(r"\w_rating\b", sql) is None
    assert "resume_ratings" not in LISTINGS_SQL
    assert applicants.count("rr.") == 1 and "rr.rated_at" in applicants


@pytest.mark.parametrize("group", ["candidate", None])
def test_only_a_recruiter_can_list_applicants(monkeypatch, group):
    recruiters = Recruiters()
    status, body = call(monkeypatch, recruiters, group=group)

    assert status == 403 and body == {"message": "You don't have access to this."}
    assert recruiters.database.queries == []


def test_nothing_is_logged(monkeypatch, capsys):
    call(monkeypatch, Recruiters())
    call(monkeypatch, Recruiters([], []))
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(("columns", "expected"), [
    ({}, {"status": "none"}),
    (insight_columns("running"), {"status": "running"}),
    (insight_columns("failed"), {"status": "failed"}),
    (insight_columns("done", None), {"status": "failed"}),
    (insight_columns("done", "not json"), {"status": "failed"}),
    (insight_columns("done", json.dumps({"sentences": []})), {"status": "failed"}),
    (insight_columns("done", json.dumps({"sentences": [{"text": 4, "evidenced_skills": [],
                                                         "not_evidenced_skills": []}]})), {"status": "failed"}),
], ids=["none", "running", "failed", "done without output", "unreadable", "no sentences", "not text"])
def test_each_insight_status_is_reported_as_the_page_needs_it(monkeypatch, columns, expected):
    _, body = call(monkeypatch, one_applicant(**columns))

    [item] = body["listings"][0]["applicants"]
    assert item["insight"] == expected


def test_a_written_insight_comes_back_with_its_sentences_model_prompt_and_date(monkeypatch):
    output = json.dumps({"sentences": [{**SENTENCES[0], "notes": "Private."}, SENTENCES[1]], "draft": "Private."})
    _, body = call(monkeypatch, one_applicant(**insight_columns("done", output, "2026-12-05T03:10:00Z")))

    [item] = body["listings"][0]["applicants"]
    assert item["insight"] == {
        "status": "done",
        "sentences": SENTENCES,
        "model_id": MODEL_ID,
        "prompt_version": "insight-v1",
        "written_at": "2026-12-05T03:10:00Z",
    }
    assert item["skills_matched_at"] == MATCHED_AT
    assert "Private." not in json.dumps(body)


def test_each_applicant_carries_its_own_insight(monkeypatch):
    written = insight_columns("done", json.dumps({"sentences": SENTENCES}), "2026-12-05T03:10:00Z")
    rows = [
        {**APPLICANT_ROWS[3], **written},
        {**APPLICANT_ROWS[4], **written},
        {**APPLICANT_ROWS[5], **insight_columns("failed")},
        {**APPLICANT_ROWS[6], **insight_columns("running")},
    ]
    _, body = call(monkeypatch, Recruiters([(USER_ID, LISTING_ROWS[0])], [(USER_ID, row) for row in rows]))

    assert [item["insight"]["status"] for item in body["listings"][0]["applicants"]] == [
        "done", "done", "failed", "running"
    ]


def test_skills_matched_at_is_when_the_submitted_resume_was_matched():
    assert "LEFT JOIN resume_ratings rr ON rr.resume_id = a.resume_id" in APPLICANTS_SQL
    rated_at = """to_char(rr.rated_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS skills_matched_at"""
    assert rated_at in APPLICANTS_SQL


def test_only_the_latest_insight_run_of_each_application_is_read():
    sql = " ".join(APPLICANTS_SQL.split())
    stale = "CASE WHEN (status = 'running' AND created_at < NOW() - make_interval(secs => 360))"
    assert f"LEFT JOIN LATERAL ( SELECT {stale} THEN 'failed' ELSE status END AS status" in sql
    assert "WHERE agent_runs.application_id = a.application_id AND output_type = 'insight'" in sql
    assert "ORDER BY created_at DESC, run_id DESC LIMIT 1 ) ins ON true" in sql
    assert """to_char(finished_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS written_at""" in sql


def test_no_run_errors_tool_calls_or_token_use_are_read_or_returned(monkeypatch):
    extra = {"insight_error": "Private error.", "tool_calls": 3, "input_tokens": 1500, "corrections": 1}
    _, body = call(monkeypatch, one_applicant(**insight_columns("failed"), **extra))

    [item] = body["listings"][0]["applicants"]
    assert item["insight"] == {"status": "failed"}
    assert "Private error." not in json.dumps(body)
    for column in ("error", "tool_calls", "input_tokens", "output_tokens", "corrections", "candidate_id"):
        assert column not in insight_columns_sql()


def insight_columns_sql():
    return APPLICANTS_SQL.split("LEFT JOIN LATERAL", 1)[1].split("ins ON true", 1)[0]

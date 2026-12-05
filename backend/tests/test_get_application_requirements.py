import json

import pytest

from conftest import USER_ID, FakeDatabase, load_function

get_application_requirements = load_function("get-application-requirements")
list_recruiter_applications = load_function("list-recruiter-applications")
REQUIREMENTS_SQL = get_application_requirements.REQUIREMENTS
LISTINGS_SQL = list_recruiter_applications.LISTINGS
APPLICANTS_SQL = list_recruiter_applications.APPLICANTS
ROUTE = "GET /recruiter/applications/{application_id}/requirements"
OTHER_USER_ID = "22222222-2222-2222-2222-222222222222"
NOT_FOUND = {"message": "We couldn't find this application."}
EVIDENCE_JOIN = "LEFT JOIN resume_skills rs ON rs.resume_id = a.resume_id AND rs.skill_id = ls.skill_id"
RESUME_GUARD = "JOIN resumes res ON res.resume_id = a.resume_id AND res.candidate_id = a.candidate_id"

FOOD_API = (
    "Campus Food Ordering API. Built REST APIs with Python and FastAPI, stored orders in PostgreSQL and packaged "
    "the service with Docker."
)
ORDERS_LINE = "Built REST APIs with FastAPI, stored orders in PostgreSQL and packaged the service with Docker."
INTERN_LINE = (
    "Software Engineering Intern, 2025. Wrote unit tests for payment services and fixed bugs found in code reviews."
)
SKILLS_LINE = "Python, SQL, PostgreSQL, Docker, Git, JavaScript, REST APIs"

LISTINGS = {
    12: (
        USER_ID,
        "Junior Backend Developer",
        "open",
        ["CI/CD", "Cloud Computing", "Docker", "Python", "REST APIs", "Software Testing", "SQL"],
    ),
    9: (USER_ID, "Data Analyst Intern", "open", ["Excel", "Power BI", "Python", "SQL", "Statistics"]),
    5: (USER_ID, "Graduate Trainee", "open", []),
    4: (USER_ID, "QA Engineer", "closed", ["Selenium", "Software Testing", "SQL"]),
    30: (OTHER_USER_ID, "Cloud Support Intern", "open", ["AWS", "Linux"]),
}

RESUME_SKILLS = {
    331: {
        "Docker": (f"  {FOOD_API}\n", "lexical"),
        "Python": (FOOD_API, "lexical"),
        "REST APIs": (f"{FOOD_API} ", "lexical"),
        "Software Testing": (f"\n{INTERN_LINE}", "semantic"),
        "SQL": (f" {ORDERS_LINE} ", "implied"),
    },
    390: {name: (SKILLS_LINE, "lexical") for name in LISTINGS[12][3]},
    332: {
        name: (SKILLS_LINE, "lexical") for name in ["CI/CD", "Docker", "Python", "REST APIs", "Software Testing", "SQL"]
    },
    333: {name: (SKILLS_LINE, "lexical") for name in ["Docker", "Python", "SQL"]},
    334: {name: (SKILLS_LINE, "lexical") for name in ["Docker", "Python", "REST APIs", "SQL"]},
    320: {name: (SKILLS_LINE, "lexical") for name in ["Excel", "Python", "SQL"]},
    321: {name: (SKILLS_LINE, "lexical") for name in ["Python", "SQL"]},
    300: {name: (SKILLS_LINE, "lexical") for name in ["Software Testing", "SQL"]},
    310: {name: (SKILLS_LINE, "lexical") for name in ["Python"]},
    900: {name: (SKILLS_LINE, "lexical") for name in ["AWS"]},
}

APPLICATIONS = {
    61: (12, 331, "Nurul Aina binti Rahman"),
    62: (12, 332, "Tan Wei Jie"),
    63: (12, 333, "Arun Kumar a/l Subramaniam"),
    64: (12, 334, "Siti Hajar binti Ismail"),
    58: (9, 320, "Muhammad Hafiz bin Azman"),
    59: (9, 321, "Chong Kai Xin"),
    65: (5, 310, "Lee Jia Hui"),
    51: (4, 300, "Lim Mei Ling"),
    70: (30, 900, "Someone Else"),
}


def requirement_rows(application_id, user_id):
    found = APPLICATIONS.get(application_id)
    if found is None:
        return []
    listing_id, resume_id, _ = found
    owner, _, _, skills = LISTINGS[listing_id]
    if owner != user_id:
        return []
    if not skills:
        return [{"name": None, "evidenced": False, "evidence": None, "match_method": None}]
    rows = []
    for name in sorted(skills, key=str.casefold):
        evidence = RESUME_SKILLS[resume_id].get(name)
        rows.append({
            "name": name,
            "evidenced": evidence is not None,
            "evidence": evidence[0] if evidence else None,
            "match_method": evidence[1] if evidence else None,
        })
    return rows


def answer(sql, params):
    if sql == REQUIREMENTS_SQL:
        return requirement_rows(params["application_id"], params["user_id"])
    if sql == LISTINGS_SQL:
        return [
            {
                "listing_id": listing_id,
                "title": title,
                "role_title": "Backend Developer",
                "location": "Selangor",
                "employment_type": "full_time",
                "status": status,
                "posted_at": "2026-12-02T01:00:00Z",
            }
            for listing_id, (owner, title, status, _) in LISTINGS.items()
            if owner == params["user_id"]
        ]
    if sql == APPLICANTS_SQL:
        rows = []
        for application_id, (listing_id, resume_id, name) in APPLICATIONS.items():
            owner, _, _, skills = LISTINGS[listing_id]
            if owner != params["user_id"]:
                continue
            rows.append({
                "application_id": application_id,
                "listing_id": listing_id,
                "candidate_name": name,
                "candidate_email": "candidate@example.com",
                "applied_at": "2026-12-02T06:30:00Z",
                "status": "submitted",
                "decided_at": None,
                "resume_file_name": "Resume.pdf",
                "required_count": len(skills),
                "evidenced_count": sum(1 for skill in skills if skill in RESUME_SKILLS[resume_id]),
            })
        return rows
    raise AssertionError(f"Unexpected query: {sql}")


def event(route, application_id=None, group="recruiter"):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    if group is None:
        del claims["cognito:groups"]
    result = {"routeKey": route, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}
    if application_id is not None:
        result["pathParameters"] = {"application_id": application_id}
    return result


def call(monkeypatch, application_id, group="recruiter"):
    database = FakeDatabase(answer)
    monkeypatch.setattr(get_application_requirements, "run_query", database)
    response = get_application_requirements.handler(event(ROUTE, application_id, group), None)
    return response["statusCode"], json.loads(response["body"]), database


def test_the_owner_gets_both_groups_in_name_order_with_trimmed_evidence(monkeypatch):
    status, body, database = call(monkeypatch, "61")

    assert status == 200
    assert body == {
        "evidenced": [
            {"name": "Docker", "evidence": FOOD_API, "match_method": "lexical"},
            {"name": "Python", "evidence": FOOD_API, "match_method": "lexical"},
            {"name": "REST APIs", "evidence": FOOD_API, "match_method": "lexical"},
            {"name": "Software Testing", "evidence": INTERN_LINE, "match_method": "semantic"},
            {"name": "SQL", "evidence": ORDERS_LINE, "match_method": "implied"},
        ],
        "not_evidenced": [{"name": "CI/CD"}, {"name": "Cloud Computing"}],
        "match": {"percent": 71, "evidenced_count": 5, "required_count": 7},
    }
    assert database.queries == [(REQUIREMENTS_SQL, {"application_id": 61, "user_id": USER_ID})]


def test_skills_come_in_the_order_the_query_sorts_them_by_name():
    assert REQUIREMENTS_SQL.strip().endswith("ORDER BY s.name")


def test_the_submitted_resume_is_used_not_the_candidates_latest(monkeypatch):
    _, body, _ = call(monkeypatch, "61")

    assert len(RESUME_SKILLS[390]) == 7
    assert body["match"]["evidenced_count"] == 5
    assert "rs.resume_id = a.resume_id" in REQUIREMENTS_SQL
    assert "latest" not in REQUIREMENTS_SQL.lower() and "ORDER BY r.resume_id" not in REQUIREMENTS_SQL


def test_the_skills_are_joined_exactly_as_the_list_counts_them():
    for sql in (REQUIREMENTS_SQL, APPLICANTS_SQL):
        assert EVIDENCE_JOIN in sql
        assert RESUME_GUARD in sql
        assert "ls.listing_id = a.listing_id" in sql
    assert "rs.skill_id IS NOT NULL AS evidenced" in REQUIREMENTS_SQL
    assert "count(rs.skill_id) AS evidenced_count" in APPLICANTS_SQL


def test_the_counts_equal_those_from_the_applications_list(monkeypatch):
    database = FakeDatabase(answer)
    monkeypatch.setattr(list_recruiter_applications, "run_query", database)
    listed = json.loads(list_recruiter_applications.handler(event("GET /recruiter/applications"), None)["body"])
    applicants = {
        applicant["application_id"]: applicant["match"]
        for listing in listed["listings"]
        for applicant in listing["applicants"]
    }

    assert sorted(applicants) == [51, 58, 59, 61, 62, 63, 64, 65]
    for application_id, match in applicants.items():
        status, body, _ = call(monkeypatch, str(application_id))
        assert status == 200
        assert body["match"] == match
        assert len(body["evidenced"]) == match["evidenced_count"]
        assert len(body["evidenced"]) + len(body["not_evidenced"]) == match["required_count"]


@pytest.mark.parametrize("application_id", ["70", "999"])
def test_another_recruiters_or_an_unknown_application_gives_404(monkeypatch, application_id):
    status, body, database = call(monkeypatch, application_id)

    assert status == 404 and body == NOT_FOUND
    assert len(database.queries) == 1


@pytest.mark.parametrize("application_id", ["abc", "0", "-1", "1.5", "01", "1" * 19, "", None])
def test_an_invalid_id_gives_404_without_a_query(monkeypatch, application_id):
    status, body, database = call(monkeypatch, application_id)

    assert status == 404 and body == NOT_FOUND
    assert database.queries == []


@pytest.mark.parametrize("group", ["candidate", None])
def test_only_a_recruiter_can_see_requirements(monkeypatch, group):
    status, body, database = call(monkeypatch, "61", group)

    assert status == 403 and body == {"message": "You don't have access to this."}
    assert database.queries == []


def test_a_listing_with_no_skills_gives_empty_groups(monkeypatch):
    status, body, _ = call(monkeypatch, "65")

    assert status == 200
    assert body == {
        "evidenced": [],
        "not_evidenced": [],
        "match": {"percent": 0, "evidenced_count": 0, "required_count": 0},
    }


def test_a_closed_listings_applicant_still_shows_requirements(monkeypatch):
    status, body, _ = call(monkeypatch, "51")

    assert status == 200
    assert body["match"] == {"percent": 67, "evidenced_count": 2, "required_count": 3}
    assert "jl.status" not in REQUIREMENTS_SQL and "'open'" not in REQUIREMENTS_SQL


def test_only_skill_names_evidence_and_match_methods_come_back(monkeypatch, capsys):
    _, body, _ = call(monkeypatch, "61")
    call(monkeypatch, "70")

    assert set(body) == {"evidenced", "not_evidenced", "match"}
    assert all(set(item) == {"name", "evidence", "match_method"} for item in body["evidenced"])
    assert all(set(item) == {"name"} for item in body["not_evidenced"])
    for hidden in ("resume_ratings", "s3_key", "file_name", "decision_reason"):
        assert hidden not in REQUIREMENTS_SQL
    assert capsys.readouterr().out == ""

import base64
import json

import pytest

from kerjaready_shared import listing_skills

from conftest import USER_ID, FakeDatabase, load_function

detect_listing_skills = load_function("detect-listing-skills")
ROUTE = "POST /recruiter/listings/detect-skills"

MOCKUP_DESCRIPTION = """We are looking for a Junior Backend Developer to join our product team in Petaling Jaya. \
You will build and maintain the services behind our logistics booking platform.

What you will do
Build REST APIs with Python and FastAPI.
Design and query PostgreSQL databases.
Write unit tests and take part in code reviews on GitHub.
Package services with Docker and deploy them to AWS.
Work in an Agile team with two-week sprints.

What we are looking for
A degree in Computer Science or a related field.
Good understanding of SQL and data structures.
Knowledge of Linux and Git.
Fresh graduates are welcome to apply."""

MOCKUP_SKILLS = [
    ("Python", "Build REST APIs with Python and FastAPI."),
    ("FastAPI", "Build REST APIs with Python and FastAPI."),
    ("REST API", "Build REST APIs with Python and FastAPI."),
    ("APIs", "Build REST APIs with Python and FastAPI."),
    ("PostgreSQL", "Design and query PostgreSQL databases."),
    ("GitHub", "Write unit tests and take part in code reviews on GitHub."),
    ("Unit testing", "Write unit tests and take part in code reviews on GitHub."),
    ("AWS", "Package services with Docker and deploy them to AWS."),
    ("Docker", "Package services with Docker and deploy them to AWS."),
    ("Agile", "Work in an Agile team with two-week sprints."),
    ("SQL", "Good understanding of SQL and data structures."),
    ("Data structures and algorithms", "Good understanding of SQL and data structures."),
    ("Linux", "Knowledge of Linux and Git."),
    ("Git", "Knowledge of Linux and Git."),
]


def database_with(known):
    def answer(sql, params):
        names = json.loads(params["names"])
        return [{"skill_id": known[name], "name": name} for name in names if name in known]
    return FakeDatabase(answer)


def every_skill():
    return {name: index + 1 for index, name in enumerate(skill for skill, _ in listing_skills.VOCABULARY)}


def event(body, group="recruiter", encode=False):
    claims = {"sub": USER_ID, "cognito:groups": f"[{group}]"}
    raw = body if isinstance(body, str) else json.dumps(body)
    if encode:
        raw = base64.b64encode(raw.encode("utf-8")).decode("ascii")
    return {"routeKey": ROUTE, "body": raw, "isBase64Encoded": encode,
            "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}


def call(monkeypatch, database, body, **options):
    monkeypatch.setattr(detect_listing_skills, "run_query", database)
    response = detect_listing_skills.handler(event(body, **options), None)
    return response["statusCode"], json.loads(response["body"])


def padded(text, length=200):
    return text + " " + "x" * (length - len(text) - 1)


def test_the_mockup_description_gives_the_mockup_skills_in_order(monkeypatch):
    known = every_skill()
    status, body = call(monkeypatch, database_with(known), {"description": MOCKUP_DESCRIPTION})

    assert status == 200
    assert [(skill["name"], skill["line"]) for skill in body["skills"]] == MOCKUP_SKILLS
    assert [skill["skill_id"] for skill in body["skills"]] == [known[name] for name, _ in MOCKUP_SKILLS]


def test_names_become_ids_with_one_query_that_passes_the_names_as_json(monkeypatch):
    database = database_with(every_skill())
    call(monkeypatch, database, {"description": MOCKUP_DESCRIPTION})

    [(sql, params)] = database.queries
    assert "jsonb_array_elements_text(CAST(:names AS jsonb))" in sql
    assert json.loads(params["names"]) == [name for name, _ in MOCKUP_SKILLS]


def test_a_name_missing_from_the_skills_table_is_skipped_and_only_its_name_is_logged(monkeypatch, capsys):
    known = every_skill()
    del known["FastAPI"]
    status, body = call(monkeypatch, database_with(known), {"description": MOCKUP_DESCRIPTION})

    assert status == 200
    assert "FastAPI" not in [skill["name"] for skill in body["skills"]]
    assert len(body["skills"]) == len(MOCKUP_SKILLS) - 1
    logged = capsys.readouterr().out
    assert json.loads(logged) == {"skills_not_in_table": ["FastAPI"]}
    assert "Petaling Jaya" not in logged and "Build REST APIs" not in logged


def test_a_description_with_no_skills_returns_an_empty_list_without_a_query(monkeypatch):
    database = database_with(every_skill())
    status, body = call(monkeypatch, database, {"description": "Ordinary words only. " * 12})

    assert status == 200 and body == {"skills": []}
    assert database.queries == []


@pytest.mark.parametrize(
    ("text", "sentences"),
    [
        ("Build APIs. Write tests.", ["Build APIs.", "Write tests."]),
        ("Is it fun? Yes! It is.", ["Is it fun?", "Yes!", "It is."]),
        ("First line\nSecond line", ["First line", "Second line"]),
        ("Skills: • Python • SQL ● Git ▪ Linux", ["Skills:", "Python", "SQL", "Git", "Linux"]),
        ("- Python\n* SQL\n– Docker", ["Python", "SQL", "Docker"]),
        ("One.\n\n\n  \nTwo.", ["One.", "Two."]),
        ("Use Node.js and ASP.NET daily.", ["Use Node.js and ASP.NET daily."]),
        ("  Padded sentence.   Next one.  ", ["Padded sentence.", "Next one."]),
    ],
)
def test_split_sentences(text, sentences):
    assert listing_skills.split_sentences(text) == sentences


def test_each_skill_keeps_the_sentence_it_was_found_in(monkeypatch):
    description = padded("We build with Python. Our team also uses Docker every day.")
    status, body = call(monkeypatch, database_with(every_skill()), {"description": description})

    assert status == 200
    lines = {skill["name"]: skill["line"] for skill in body["skills"]}
    assert lines["Python"] == "We build with Python."
    assert lines["Docker"].startswith("Our team also uses Docker every day.")


@pytest.mark.parametrize("length", [200, 5000])
def test_the_length_limits_are_inclusive(monkeypatch, length):
    status, _ = call(monkeypatch, database_with(every_skill()), {"description": padded("Python.", length)})
    assert status == 200


def test_199_characters_gives_400_with_the_count(monkeypatch):
    database = database_with(every_skill())
    status, body = call(monkeypatch, database, {"description": "   " + "x" * 199 + "   "})

    assert status == 400
    assert body == {"message": "Write at least 200 characters so skills can be detected. You have 199."}
    assert database.queries == []


def test_5001_characters_gives_400_with_the_count(monkeypatch):
    status, body = call(monkeypatch, database_with(every_skill()), {"description": "x" * 5001})

    assert status == 400
    assert body == {"message": "Shorten the description to 5,000 characters or fewer. You have 5,001."}


@pytest.mark.parametrize("body", ["not json", "[]", {}, {"description": None}, {"description": 42}])
def test_a_missing_or_invalid_description_gives_400(monkeypatch, body):
    database = database_with(every_skill())
    status, response = call(monkeypatch, database, body)

    assert status == 400 and response == {"message": "Enter a job description."}
    assert database.queries == []


def test_a_base64_body_is_read(monkeypatch):
    status, body = call(monkeypatch, database_with(every_skill()), {"description": MOCKUP_DESCRIPTION}, encode=True)
    assert status == 200 and len(body["skills"]) == len(MOCKUP_SKILLS)


def test_a_candidate_cannot_detect_skills(monkeypatch):
    database = database_with(every_skill())
    status, _ = call(monkeypatch, database, {"description": MOCKUP_DESCRIPTION}, group="candidate")
    assert status == 403 and database.queries == []

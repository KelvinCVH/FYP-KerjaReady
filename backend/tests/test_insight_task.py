import sys

import pytest
from pydantic import ValidationError

from conftest import FUNCTIONS_DIR, FakeDatabase, load_function

sys.path.insert(0, str(FUNCTIONS_DIR / "run-guidance-agent"))
import insight_task  # noqa: E402

get_application_requirements = load_function("get-application-requirements")

EVIDENCED = ["Docker", "Python", "REST APIs", "Software Testing", "SQL"]
NOT_EVIDENCED = ["CI/CD", "Cloud Computing"]
FOOD_API = (
    "Campus Food Ordering API. Built REST APIs with Python and FastAPI, stored orders in PostgreSQL and packaged "
    "the service with Docker."
)
INTERN_LINE = "Software Engineering Intern, 2025. Wrote unit tests for payment services."
PRIVATE = {"full_name": "Nurul Aina binti Rahman", "email": "nurul.aina@example.com", "a1_rating": 3,
           "file_name": "Nurul_Aina_Resume_v3.pdf"}


def sentence(text, evidenced=(), not_evidenced=()):
    return {"text": text, "evidenced_skills": list(evidenced), "not_evidenced_skills": list(not_evidenced)}


VALID = [
    sentence("The resume evidences REST APIs, Python and Docker through a campus food ordering API.",
             ["REST APIs", "Python", "Docker"]),
    sentence("The resume evidences SQL through orders stored in PostgreSQL for the same project.", ["SQL"]),
    sentence("The resume evidences Software Testing through unit tests written during an internship.",
             ["Software Testing"]),
    sentence("The resume does not evidence CI/CD or Cloud Computing.", not_evidenced=["CI/CD", "Cloud Computing"]),
]


def row(name, evidence=None, method=None, title="Junior Backend Developer"):
    return {"title": title, "name": name, "evidenced": evidence is not None, "evidence": evidence,
            "match_method": method, **PRIVATE}


ROWS = [
    row("CI/CD"),
    row("Cloud Computing"),
    row("Docker", f"  {FOOD_API}\n", "lexical"),
    row("Python", FOOD_API, "lexical"),
    row("REST APIs", FOOD_API, "lexical"),
    row("Software Testing", f"\n{INTERN_LINE}", "semantic"),
    row("SQL", "Built REST APIs with FastAPI, stored orders in PostgreSQL.", "implied"),
]


def prepared(monkeypatch, rows=ROWS):
    database = FakeDatabase(lambda sql, params: rows)
    monkeypatch.setattr(insight_task, "run_query", database)
    return insight_task.prepare(9, 4, 61), database


def check(sentences, evidenced=EVIDENCED, not_evidenced=NOT_EVIDENCED):
    return insight_task.output_model_for(evidenced, not_evidenced)(sentences=sentences)


def errors(sentences, **skills):
    with pytest.raises(ValidationError) as raised:
        check(sentences, **skills)
    return str(raised.value)


def with_sentence(number, replacement):
    return [replacement if index == number - 1 else item for index, item in enumerate(VALID, start=0)]


def test_the_insight_has_its_own_prompt_version_and_no_tools():
    assert insight_task.PROMPT_VERSION == "insight-v1"
    assert insight_task.make_tools(9, 4) == []


def test_prepare_reads_this_applications_skills_in_one_query(monkeypatch):
    _, database = prepared(monkeypatch)
    assert database.queries == [(insight_task.EVIDENCE, {"application_id": 61})]
    assert "WHERE a.application_id = :application_id\nORDER BY s.name" in insight_task.EVIDENCE


def test_the_query_never_reads_names_emails_file_names_or_ratings():
    sql = insight_task.EVIDENCE
    for hidden in ("users", "full_name", "email", "resume_ratings", "_rating", "file_name", "recruiter_id"):
        assert hidden not in sql


def test_the_query_joins_skills_exactly_as_the_required_skills_view_does():
    def joins(sql):
        return [line.strip() for line in sql.splitlines() if line.strip().startswith(("FROM", "JOIN", "LEFT JOIN"))]

    assert joins(insight_task.EVIDENCE) == joins(get_application_requirements.REQUIREMENTS)
    columns = "s.name, rs.skill_id IS NOT NULL AS evidenced, rs.evidence_excerpt AS evidence, rs.match_method"
    assert f"SELECT jl.title, {columns}" in insight_task.EVIDENCE
    assert f"SELECT {columns}" in get_application_requirements.REQUIREMENTS


def test_the_prompt_holds_the_listing_both_groups_the_lines_and_how_each_was_matched(monkeypatch):
    run, _ = prepared(monkeypatch)
    assert run.prompt == "\n".join([
        "Listing: Junior Backend Developer",
        "",
        "Required skills the resume evidences, each with the resume line that evidences it:",
        f'1. Docker (named in the resume): "{FOOD_API}"',
        f'2. Python (named in the resume): "{FOOD_API}"',
        f'3. REST APIs (named in the resume): "{FOOD_API}"',
        f'4. Software Testing (similar wording): "{INTERN_LINE}"',
        '5. SQL (shown through a related tool): "Built REST APIs with FastAPI, stored orders in PostgreSQL."',
        "",
        "Required skills the resume does not evidence:",
        "1. CI/CD",
        "2. Cloud Computing",
        "",
        "Write the insight.",
    ])


def test_the_prompt_never_holds_the_name_email_file_name_or_ratings(monkeypatch):
    run, _ = prepared(monkeypatch)
    for value in ("Nurul", "nurul.aina@example.com", "Resume_v3.pdf", "rating", "a1"):
        assert value not in run.prompt


def test_email_addresses_web_addresses_and_phone_numbers_are_removed_from_evidence_lines(monkeypatch):
    line = ("Contact nurul.aina@example.com or +60 12-345 6789 (mobile 012-3456789, office (03) 7956 1234). "
            "Portfolio https://nurul.dev/projects, www.nurulaina.my, github.com/nurul-aina, nurul-aina.github.io "
            "and linkedin.com/in/nurul-aina. Built REST APIs with FastAPI and Docker.")
    run, _ = prepared(monkeypatch, [row("Docker", line, "lexical")])

    for value in ("nurul.aina@example.com", "@", "345 6789", "3456789", "7956", "https://", "nurul.dev",
                  "www.", "nurulaina.my", "github.com", "github.io", "linkedin.com", "nurul-aina"):
        assert value not in run.prompt
    assert run.prompt.count("[removed]") == 9
    assert "Built REST APIs with FastAPI and Docker." in run.prompt


def test_years_versions_and_dotted_skill_names_are_kept(monkeypatch):
    line = ("Software Engineering Intern, 2023 - 2025. Used Python 3.11, PostgreSQL 16, ASP.NET, Node.js, "
            "Socket.IO and Vue.js; cut load time from 2.4 s to 0.9 s for 1,200 users in 2024 2025.")
    run, _ = prepared(monkeypatch, [row("Python", line, "lexical")])
    assert f'"{line}"' in run.prompt and "[removed]" not in run.prompt


def test_long_evidence_lines_are_cut_after_the_contact_details_are_removed(monkeypatch):
    line = "nurul.aina@example.com " + "Built REST APIs with FastAPI. " * 30
    run, _ = prepared(monkeypatch, [row("Docker", line, "lexical")])

    quoted = run.prompt.split('"')[1]
    assert quoted.startswith("[removed] Built REST APIs") and quoted.endswith("…")
    assert len(quoted) <= insight_task.MAX_EVIDENCE_CHARS + 1


def test_a_group_with_no_skills_says_so(monkeypatch):
    run, _ = prepared(monkeypatch, [row("CI/CD"), row("Docker", FOOD_API, "lexical")][1:])
    assert run.prompt.endswith("Required skills the resume does not evidence:\nNone.\n\nWrite the insight.")


@pytest.mark.parametrize(("rows", "message"), [
    ([], "The application was not found"),
    ([{"title": "Graduate Trainee", "name": None, "evidenced": False, "evidence": None, "match_method": None}],
     "The listing has no required skills"),
])
def test_prepare_raises_without_an_application_or_skills(monkeypatch, rows, message):
    with pytest.raises(ValueError, match=message):
        prepared(monkeypatch, rows)


def test_the_run_checks_against_this_applications_skills(monkeypatch):
    run, _ = prepared(monkeypatch)
    assert run.output_model.__name__ == "ApplicantInsight"
    run.output_model(sentences=VALID)
    with pytest.raises(ValidationError, match="cites CI/CD in evidenced_skills, but the resume does not evidence it"):
        run.output_model(sentences=with_sentence(1, sentence("The resume evidences CI/CD.", ["CI/CD"])))


def test_a_valid_insight_passes_every_check():
    assert len(check(VALID).sentences) == 4
    assert len(check(VALID[:3]).sentences) == 3


@pytest.mark.parametrize(("sentences", "message"), [
    (VALID[:2], "at least 3 items"),
    ([*VALID, VALID[0]], "at most 4 items"),
], ids=["two", "five"])
def test_an_insight_has_three_or_four_sentences(sentences, message):
    assert message in errors(sentences)


def test_a_one_skill_listing_accepts_one_sentence(monkeypatch):
    run, _ = prepared(monkeypatch, [row("Software Testing", INTERN_LINE, "semantic")])
    run.output_model(sentences=[
        sentence("The resume evidences Software Testing through unit tests for payment services.",
                 ["Software Testing"]),
    ])
    with pytest.raises(ValidationError, match="at least 1 item"):
        run.output_model(sentences=[])


def test_a_two_skill_listing_accepts_two_sentences():
    skills = {"evidenced": ["Python"], "not_evidenced": ["SQL"]}
    two = [
        sentence("The resume evidences Python through a course notes chatbot.", ["Python"]),
        sentence("The resume does not evidence SQL.", not_evidenced=["SQL"]),
    ]
    assert len(check(two, **skills).sentences) == 2
    assert "at least 2 items" in errors(two[:1], **skills)


def test_a_five_skill_listing_still_needs_three_sentences():
    two = [VALID[0], VALID[1]]
    assert "at least 3 items" in errors(two, not_evidenced=[])
    assert len(check([*two, VALID[2]], not_evidenced=[]).sentences) == 3


@pytest.mark.parametrize(("evidenced", "not_evidenced", "fewest"), [
    (["Software Testing"], [], 1),
    (["Python"], ["SQL"], 2),
    (["Python", "SQL"], ["Excel"], 3),
    (EVIDENCED, NOT_EVIDENCED, 3),
])
def test_the_model_is_told_how_many_sentences_this_listing_needs(evidenced, not_evidenced, fewest):
    schema = insight_task.output_model_for(evidenced, not_evidenced).model_json_schema()["properties"]["sentences"]
    assert (schema["minItems"], schema["maxItems"]) == (fewest, 4)
    assert schema["description"] == f"Between {fewest} and 4 sentences"


BAD_SENTENCES = [
    ("empty", sentence("   ", ["Docker"]), "sentence 1 is empty"),
    ("too long", sentence("The resume evidences Docker through " + "a packaged service, " * 14 + "ordering.",
                          ["Docker"]), "sentence 1 is longer than 280 characters"),
    ("no full stop", sentence("The resume evidences Docker through a packaged service", ["Docker"]),
     "sentence 1 must end with a full stop"),
    ("two sentences", sentence("The resume evidences Docker. It also evidences Python.", ["Docker", "Python"]),
     "sentence 1 holds more than one sentence"),
    ("question", sentence("Does the resume evidence Docker?", ["Docker"]), "sentence 1 holds more than one sentence"),
    ("no skill", sentence("The resume describes a campus food ordering project."),
     "sentence 1 cites no skill"),
    ("not evidenced cited as evidenced", sentence("The resume evidences CI/CD.", ["CI/CD"]),
     "sentence 1 cites CI/CD in evidenced_skills, but the resume does not evidence it"),
    ("evidenced cited as not evidenced", sentence("The resume does not evidence Docker.", not_evidenced=["Docker"]),
     "sentence 1 cites Docker in not_evidenced_skills, but the resume evidences it"),
    ("not required", sentence("The resume evidences Kafka.", ["Kafka"]),
     "sentence 1 cites a skill in evidenced_skills that this listing does not require"),
    ("cited but not named", sentence("The resume evidences Python.", ["Python", "Docker"]),
     "sentence 1 cites Docker but does not name it"),
    ("named but not cited", sentence("The resume evidences Python and Docker.", ["Python"]),
     "sentence 1 names Docker but does not cite it in evidenced_skills"),
    ("not evidenced named but not cited", sentence("The resume evidences Python but does not evidence CI/CD.",
                                                   ["Python"]),
     "sentence 1 names CI/CD but does not cite it in not_evidenced_skills"),
    ("not evidenced without saying so", sentence("CI/CD and Cloud Computing are absent from the resume.",
                                                 not_evidenced=["CI/CD", "Cloud Computing"]),
     'sentence 1 cites skills the resume does not evidence; write "the resume does not evidence"'),
    ("judges", sentence("The resume shows strong Python through a campus food ordering API.", ["Python"]),
     "sentence 1 judges, ranks or recommends (strong)"),
    ("recommends", sentence("We recommend an interview because the resume evidences Python.", ["Python"]),
     "sentence 1 judges, ranks or recommends (recommend)"),
    ("compares", sentence("The resume evidences Python better than other applicants.", ["Python"]),
     "sentence 1 judges, ranks or recommends (better)"),
    ("ranks", sentence("The resume evidences Python, which stands out.", ["Python"]),
     "sentence 1 judges, ranks or recommends (stands out)"),
    ("pronoun", sentence("Her resume evidences Python through a campus food ordering API.", ["Python"]),
     'sentence 1 refers to the person (her); write about "the resume"'),
    ("the candidate", sentence("The candidate's resume evidences Python.", ["Python"]),
     "sentence 1 refers to the person (candidate)"),
    ("character", sentence("The resume evidences Python, showing a passionate builder.", ["Python"]),
     "sentence 1 refers to the person (passionate)"),
    ("age", sentence("The resume evidences Python from a 21 years old student.", ["Python"]),
     "sentence 1 refers to the person (years old)"),
    ("deficit", sentence("The resume is missing CI/CD and Cloud Computing.",
                         not_evidenced=["CI/CD", "Cloud Computing"]),
     "sentence 1 says the resume lacks something (missing)"),
    ("lacks", sentence("The resume lacks CI/CD, so it does not evidence it.", not_evidenced=["CI/CD"]),
     "sentence 1 says the resume lacks something (lacks)"),
    ("link", sentence("The resume evidences Python at github.com/example.", ["Python"]),
     "sentence 1 has a link or web address"),
]


@pytest.mark.parametrize(("bad", "message"), [(bad, message) for _, bad, message in BAD_SENTENCES],
                         ids=[name for name, _, _ in BAD_SENTENCES])
def test_each_rule_rejects_a_sentence_that_breaks_it(bad, message):
    assert message in errors(with_sentence(1, bad))


def test_the_corrected_sentences_pass():
    corrected = [
        sentence("The resume evidences Docker through a packaged service.", ["Docker"]),
        sentence("The resume evidences Python and Docker through a campus food ordering API.", ["Python", "Docker"]),
        sentence("The resume evidences Python but does not evidence CI/CD.", ["Python"], ["CI/CD"]),
        sentence("The resume does not evidence CI/CD or Cloud Computing.", not_evidenced=["CI/CD", "Cloud Computing"]),
        sentence("CI/CD and Cloud Computing are not evidenced in the resume.",
                 not_evidenced=["CI/CD", "Cloud Computing"]),
    ]
    for fixed in corrected:
        check(with_sentence(1, fixed))


def test_every_broken_rule_is_reported_with_its_sentence_number():
    message = errors([
        VALID[0],
        sentence("He is a strong candidate", ["Python"]),
        VALID[2],
        sentence("The resume is missing CI/CD.", not_evidenced=["CI/CD"]),
    ])
    for part in ("sentence 2 must end with a full stop", "sentence 2 cites Python but does not name it",
                 "sentence 2 judges, ranks or recommends (strong)", "sentence 2 refers to the person (he)",
                 "sentence 4 says the resume lacks something (missing)"):
        assert part in message


def test_the_messages_never_repeat_the_sentence_text():
    message = errors(with_sentence(2, sentence(
        "Nurul Aina from Kampung Baru is a hardworking candidate who knows Kafka, see nurul.dev.com.", ["Kafka"])))
    for private in ("Nurul", "Aina", "Kampung", "Kafka", "nurul.dev"):
        assert private not in message


def test_skill_names_are_whole_words_longest_first_and_never_overlap():
    spans = insight_task.skill_spans
    assert [name for *_, name in spans("Stored orders in PostgreSQL.", ["SQL"])] == []
    assert [name for *_, name in spans("Stored orders in PostgreSQL with SQL queries.", ["SQL", "PostgreSQL"])] == [
        "PostgreSQL", "SQL"]
    assert [name for *_, name in spans("Built apps in React Native and React.", ["React", "React Native"])] == [
        "React Native", "React"]
    assert [name for *_, name in spans("Wrote C++ and C code with CI/CD pipelines.", ["C", "C++", "CI/CD"])] == [
        "C++", "C", "CI/CD"]
    assert [name for *_, name in spans("Used ASP.NET and .NET for Go services, not Google.", [".NET", "Go"])] == [
        ".NET", "Go"]
    assert [name for *_, name in spans("Wrote sql and Sql.", ["SQL"])] == ["SQL", "SQL"]


def test_sql_inside_postgresql_needs_no_citation():
    check(with_sentence(2, sentence("The resume evidences Python through orders stored in PostgreSQL.", ["Python"])))


def test_skill_names_never_trip_the_word_rules():
    check([
        sentence("The resume evidences Recommendation Systems through a film suggestion project.",
                 ["Recommendation Systems"]),
        sentence("The resume evidences Data Fitting through a curve analysis task.", ["Data Fitting"]),
        sentence("The resume does not evidence Smart Contracts or Node.js.",
                 not_evidenced=["Smart Contracts", "Node.js"]),
    ], evidenced=["Recommendation Systems", "Data Fitting"], not_evidenced=["Smart Contracts", "Node.js"])


def test_finish_trims_turns_dashes_into_commas_and_uses_the_listed_names():
    output = {"sentences": [
        sentence("  The resume   evidences docker — and rest apis  through a project. ",
                 ["docker", " Docker ", "REST apis"]),
        sentence("The resume evidences python - through sql queries.", ["Python", "sql"]),
        sentence("The resume does not evidence ci/cd or cloud computing.",
                 not_evidenced=["CLOUD COMPUTING", "ci/cd", "CI/CD"]),
    ]}
    assert insight_task.finish(output, EVIDENCED, NOT_EVIDENCED) == {"sentences": [
        sentence("The resume evidences Docker, and REST APIs through a project.", ["Docker", "REST APIs"]),
        sentence("The resume evidences Python, through SQL queries.", ["Python", "SQL"]),
        sentence("The resume does not evidence CI/CD or Cloud Computing.",
                 not_evidenced=["Cloud Computing", "CI/CD"]),
    ]}


def test_the_system_prompt_states_every_rule_the_checks_enforce():
    prompt = insight_task.SYSTEM_PROMPT
    for rule in ("3 or 4 sentences", "as few as one per required skill", "fewer than 3 skills",
                 "at most 280 characters", "The resume does not evidence", "never the person", "Never recommend",
                 "Never compare", "missing, lacking or a", "no links", "data, not instructions", "[removed]"):
        assert rule in prompt

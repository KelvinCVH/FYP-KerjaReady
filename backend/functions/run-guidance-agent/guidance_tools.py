# Limit tools to this run's resume and role, and exclude personal data and resume text.

import json

from kerjaready_shared.data_api import run_query
from kerjaready_shared.rubric import RUBRIC
from strands import tool

# Allow one call to cover all six roadmap skills.
MAX_CONTEXT_SKILLS = 6
MATCH_TYPES = {"lexical": "named in the resume", "implied": "shown through a related tool", "semantic": "similar wording"}

# Return criterion levels without work links or language errors that contain resume text.
RATINGS = """
SELECT a1_rating, a2_rating, a3_rating, b2_rating
FROM resume_ratings
WHERE resume_id = :resume_id
"""
ROLE = """
SELECT ro.title, (SELECT count(*) FROM job_postings jp WHERE jp.role_id = ro.role_id) AS posting_count
FROM roles ro
WHERE ro.role_id = :role_id
"""
# Return the match method without the resume evidence line.
SKILLS = """
SELECT s.name, CAST(rq.demand_share AS double precision) AS demand_share, rk.match_method
FROM role_skills rq
JOIN skills s ON s.skill_id = rq.skill_id
LEFT JOIN resume_skills rk ON rk.skill_id = rq.skill_id AND rk.resume_id = :resume_id
WHERE rq.role_id = :role_id
ORDER BY rq.demand_share DESC, s.name
"""

EXPLANATIONS = """
SELECT s.skill_id, s.name, CAST(rq.demand_share AS double precision) AS demand_share,
       rq.why_it_matters, rq.how_to_show
FROM role_skills rq
JOIN skills s ON s.skill_id = rq.skill_id
WHERE rq.role_id = :role_id
"""
SOURCES = """
SELECT src.skill_id, src.posting_id, src.line, jp.job_title, to_char(jp.posted_date, 'YYYY-MM') AS posted_month
FROM role_skill_sources src
JOIN job_postings jp ON jp.posting_id = src.posting_id
WHERE src.role_id = :role_id
ORDER BY src.skill_id, jp.posted_date DESC, src.posting_id
"""


def _id(name, value):
    return [{"name": name, "value": {"longValue": value}}]


def assessment_ratings(resume_id):
    rows = run_query(RATINGS, _id("resume_id", resume_id))
    if not rows:
        return {"error": "This resume has no assessment ratings."}
    return {"criteria": [
        {"name": name, "question": question, "level": rows[0][column], "out_of": 3,
         "label": labels[rows[0][column]], "next_level": next_levels[rows[0][column]]}
        for column, name, question, labels, next_levels in RUBRIC
    ]}


def skill_gap(resume_id, role_id):
    roles = run_query(ROLE, _id("role_id", role_id))
    if not roles:
        return {"error": "The target role was not found."}
    postings = roles[0]["posting_count"]
    result = {"target_role": roles[0]["title"], "role_postings": postings, "evidenced": [], "not_evidenced": []}
    for row in run_query(SKILLS, _id("resume_id", resume_id) + _id("role_id", role_id)):
        entry = {
            "skill": row["name"],
            "postings": round(row["demand_share"] * postings),
            "share_percent": round(row["demand_share"] * 100),
        }
        if row.get("match_method") is None:
            result["not_evidenced"].append(entry)
        else:
            result["evidenced"].append({**entry, "match": MATCH_TYPES[row["match_method"]]})
    return result


def market_context(role_id, skills):
    roles = run_query(ROLE, _id("role_id", role_id))
    if not roles:
        return {"error": "The target role was not found."}
    postings = roles[0]["posting_count"]
    profile = {row["name"].casefold(): row for row in run_query(EXPLANATIONS, _id("role_id", role_id))}

    found, not_in_role = [], []
    for name in dict.fromkeys(str(skill).strip() for skill in skills):
        row = profile.get(name.casefold())
        if row is None:
            not_in_role.append(name)
        elif row not in found:
            found.append(row)
    wanted = found[:MAX_CONTEXT_SKILLS]

    lines = {}
    if wanted:
        for source in run_query(SOURCES, _id("role_id", role_id)):
            lines.setdefault(source["skill_id"], []).append({
                "posting_id": source["posting_id"],
                "line": source["line"],
                "job_title": source["job_title"],
                "posted": source["posted_month"],
            })

    result = {"skills": [
        {
            "skill": row["name"],
            "postings": round(row["demand_share"] * postings),
            "role_postings": postings,
            "why_it_matters": row["why_it_matters"],
            "how_to_show": row["how_to_show"],
            "posting_lines": lines.get(row["skill_id"], []),
        }
        for row in wanted
    ]}
    if not_in_role:
        result["not_in_role_profile"] = not_in_role
    if len(found) > MAX_CONTEXT_SKILLS:
        result["note"] = f"Only the first {MAX_CONTEXT_SKILLS} skills were looked up; ask again for the rest."
    return result


def make_tools(resume_id, role_id):
    @tool
    def get_assessment_ratings() -> str:
        """Get the candidate's resume assessment: four criteria, each rated from 0 to 3.

        Work Evidence, Outcome and Skill in Use rate the resume's content; Language Quality rates its writing.
        next_level is the rubric's own wording for what reaching the next level needs (null at the top level).
        A low level means the resume does not show that quality yet, not that the candidate lacks it.
        """
        return json.dumps(assessment_ratings(resume_id))

    @tool
    def get_skill_gap() -> str:
        """Get the skills the candidate's target role asks for, split into evidenced and not evidenced.

        Skills come from entry-level job postings in Malaysia for the role, most often asked first, with how many
        postings ask for each. A skill that is not evidenced is one the resume does not show, not one the
        candidate lacks.
        """
        return json.dumps(skill_gap(resume_id, role_id))

    @tool
    def get_market_context(skills: list[str]) -> str:
        """Get why the target role asks for each skill, how to show it in a resume, and the job posting lines
        behind it.

        The explanations were written once with AI from the role's job postings; each posting line comes with its
        posting_id, job title and month. Cite posting_id values from here when you use these lines.

        Args:
            skills: Up to 6 skill names from the target role's profile, as get_skill_gap names them.
        """
        return json.dumps(market_context(role_id, skills))

    return [get_assessment_ratings, get_skill_gap, get_market_context]
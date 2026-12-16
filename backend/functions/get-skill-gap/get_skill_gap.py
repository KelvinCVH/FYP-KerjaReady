# Group target-role skills by resume evidence and show demand and source postings.

from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.resume_status import DONE, UPLOADING

NOT_FOUND = {"message": "We couldn’t find that resume."}
NOT_ASSESSED = {"message": "This resume hasn’t finished its assessment yet."}

# With no postings, the count is zero and both date bounds are null.
RESUME_AND_ROLE = """
SELECT r.status, u.target_role_id AS role_id, ro.title,
       p.posting_count, p.first_posted, p.last_posted
FROM resumes r
JOIN users u ON u.user_id = r.candidate_id
LEFT JOIN roles ro ON ro.role_id = u.target_role_id
LEFT JOIN LATERAL (
    SELECT count(*) AS posting_count,
           to_char(min(jp.posted_date), 'YYYY-MM-DD') AS first_posted,
           to_char(max(jp.posted_date), 'YYYY-MM-DD') AS last_posted
    FROM job_postings jp
    WHERE jp.role_id = u.target_role_id
) p ON true
WHERE r.resume_id = :resume_id AND r.candidate_id = CAST(:user_id AS uuid)
"""

# Keep every role skill, including skills with no evidence in the resume.
ROLE_SKILLS = """
SELECT s.skill_id, s.name, CAST(rq.demand_share AS double precision) AS demand_share,
       rk.evidence_excerpt AS evidence, rk.match_method, rq.why_it_matters, rq.how_to_show
FROM role_skills rq
JOIN skills s ON s.skill_id = rq.skill_id
LEFT JOIN resume_skills rk ON rk.skill_id = rq.skill_id AND rk.resume_id = :resume_id
WHERE rq.role_id = :role_id
ORDER BY rq.demand_share DESC, s.name
"""

EXPLANATION_SOURCES = """
SELECT src.skill_id, src.posting_id, src.line, jp.job_title, to_char(jp.posted_date, 'YYYY-MM-DD') AS posted_date
FROM role_skill_sources src
JOIN job_postings jp ON jp.posting_id = src.posting_id
WHERE src.role_id = :role_id
ORDER BY src.skill_id, jp.posted_date DESC, src.posting_id
"""


def _long(name, value):
    return {"name": name, "value": {"longValue": value}}


@api_handler
def handler(event, user):
    value = (event.get("pathParameters") or {}).get("resume_id") or ""
    if not value.isdigit():
        return 404, NOT_FOUND
    resume_id = int(value)

    rows = run_query(RESUME_AND_ROLE, [_long("resume_id", resume_id),
                                       {"name": "user_id", "value": {"stringValue": user["user_id"]}}])
    if not rows or rows[0]["status"] == UPLOADING:
        return 404, NOT_FOUND
    row = rows[0]
    if row["status"] != DONE:
        return 409, NOT_ASSESSED

    result = {"resume_id": resume_id, "target_role": None, "evidenced": [], "not_evidenced": []}
    if row.get("role_id") is None:
        return 200, result

    posting_count = row["posting_count"]
    result["target_role"] = {
        "role_id": row["role_id"],
        "title": row["title"],
        "posting_count": posting_count,
        "first_posted": row.get("first_posted"),
        "last_posted": row.get("last_posted"),
    }
    skills = run_query(ROLE_SKILLS, [_long("resume_id", resume_id), _long("role_id", row["role_id"])])
    sources = {}
    if any(skill.get("evidence") is None for skill in skills):
        for source in run_query(EXPLANATION_SOURCES, [_long("role_id", row["role_id"])]):
            sources.setdefault(source["skill_id"], []).append({
                "posting_id": source["posting_id"],
                "line": source["line"],
                "job_title": source["job_title"],
                "posted_date": source["posted_date"],
            })

    for skill in skills:
        entry = {
            "skill_id": skill["skill_id"],
            "name": skill["name"],
            "demand_share": skill["demand_share"],
            "postings": round(skill["demand_share"] * posting_count),
        }
        if skill.get("evidence") is None:
            result["not_evidenced"].append({
                **entry,
                "why_it_matters": skill.get("why_it_matters"),
                "how_to_show": skill.get("how_to_show"),
                "sources": sources.get(skill["skill_id"], []),
            })
        else:
            result["evidenced"].append({**entry, "evidence": skill["evidence"], "match_method": skill["match_method"]})
    return 200, result
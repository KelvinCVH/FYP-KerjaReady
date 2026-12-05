from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.applications import NOT_FOUND, path_application_id
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_validation import long, text
from kerjaready_shared.match_scores import match_score

REQUIREMENTS = """
SELECT s.name, rs.skill_id IS NOT NULL AS evidenced, rs.evidence_excerpt AS evidence, rs.match_method
FROM applications a
JOIN job_listings jl ON jl.listing_id = a.listing_id
JOIN resumes res ON res.resume_id = a.resume_id AND res.candidate_id = a.candidate_id
LEFT JOIN listing_skills ls ON ls.listing_id = a.listing_id
LEFT JOIN skills s ON s.skill_id = ls.skill_id
LEFT JOIN resume_skills rs ON rs.resume_id = a.resume_id AND rs.skill_id = ls.skill_id
WHERE a.application_id = :application_id AND jl.recruiter_id = CAST(:user_id AS uuid)
ORDER BY s.name
"""


@api_handler
def handler(event, user):
    application_id = path_application_id(event)
    if application_id is None:
        return 404, NOT_FOUND

    rows = run_query(REQUIREMENTS, [long("application_id", application_id), text("user_id", user["user_id"])])
    if not rows:
        return 404, NOT_FOUND

    skills = [row for row in rows if row.get("name") is not None]
    evidenced = [
        {"name": row["name"], "evidence": row["evidence"].strip(), "match_method": row["match_method"]}
        for row in skills
        if row["evidenced"]
    ]
    not_evidenced = [{"name": row["name"]} for row in skills if not row["evidenced"]]
    return 200, {
        "evidenced": evidenced,
        "not_evidenced": not_evidenced,
        "match": match_score(len(evidenced), len(skills)),
    }

import json
import re
from pathlib import Path

import kerjaready_shared
from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_options import description_error
from kerjaready_shared.request_body import read_json_body
from kerjaready_shared.skill_matching import find_skills, load_vocabulary

VOCABULARY = load_vocabulary(Path(kerjaready_shared.__file__).with_name("skill_vocabulary.csv"))

NO_DESCRIPTION = {"message": "Enter a job description."}

BULLETS = re.compile(r"[•●▪◦‣∙·]")
LEADING_MARK = re.compile(r"^[-*–]\s+")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")

SKILL_IDS = """
SELECT skill_id, name
FROM skills
WHERE name IN (SELECT jsonb_array_elements_text(CAST(:names AS jsonb)))
"""


def split_sentences(text):
    sentences = []
    for line in BULLETS.sub("\n", text).splitlines():
        for part in SENTENCE_END.split(line.strip()):
            sentence = LEADING_MARK.sub("", part.strip()).strip()
            if sentence:
                sentences.append(sentence)
    return sentences


def detect_skills(description):
    return find_skills("\n".join(split_sentences(description)), VOCABULARY)


@api_handler
def handler(event, user):
    body = read_json_body(event)
    if body is None or not isinstance(body.get("description"), str):
        return 400, NO_DESCRIPTION

    description = body["description"].strip()
    error = description_error(description)
    if error:
        return 400, {"message": error}

    found = detect_skills(description)
    if not found:
        return 200, {"skills": []}

    rows = run_query(SKILL_IDS, [{"name": "names", "value": {"stringValue": json.dumps(list(found))}}])
    ids = {row["name"]: row["skill_id"] for row in rows}
    missing = [name for name in found if name not in ids]
    if missing:
        print(json.dumps({"skills_not_in_table": missing}))

    skills = [{"skill_id": ids[name], "name": name, "line": line} for name, line in found.items() if name in ids]
    return 200, {"skills": skills}

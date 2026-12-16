# Match direct mentions first, add skills they imply, then match remaining skills semantically.

import re

import numpy as np

from skill_matching import EDUCATION_LINE, find_skills

# Recalibrate cosine similarity thresholds when the embedding model or skill vocabulary changes.
SEMANTIC_SCORE = "raw"
SEMANTIC_THRESHOLD = 0.8862

MIN_WORDS = 4  # Leave short lines to rule-based matching.
MAX_LINES = 150
MAX_EVIDENCE_CHARS = 500
# Recognize PDF bullets, including glyphs decoded as letters or symbols.
LEADING_BULLET = re.compile(r"^[^A-Za-z0-9(\"'\s]\s+")


def evidence_text(line):
    return LEADING_BULLET.sub("", line.strip())[:MAX_EVIDENCE_CHARS]


def semantic_lines(text):
    # Skip duplicates, short lines, and education lines during semantic matching.
    seen, lines = set(), []
    for raw_line in text.splitlines():
        line = " ".join(raw_line.split())
        if len(line.split()) < MIN_WORDS or EDUCATION_LINE.search(line) or line in seen:
            continue
        seen.add(line)
        lines.append(line)
        if len(lines) == MAX_LINES:
            break
    return lines


def line_skill_scores(lines, embedder):
    # Return line-by-skill matrices in the embedder's skill order.
    raw = embedder.embed(lines) @ embedder.skill_vectors.T
    spread = np.maximum(raw.std(axis=1, keepdims=True), 1e-6)
    return {"raw": raw, "relative": (raw - raw.mean(axis=1, keepdims=True)) / spread}


def match_resume_skills(text, vocabulary, embedder, implications):
    lexical = find_skills(text, vocabulary)
    matches = [{"skill": skill, "evidence": evidence_text(line), "method": "lexical"} for skill, line in lexical.items()]
    found = set(lexical)
    for skill, line in lexical.items():
        for broader in implications.get(skill, []):
            if broader not in found:
                found.add(broader)
                matches.append({"skill": broader, "evidence": evidence_text(line), "method": "implied"})

    lines = semantic_lines(text) if SEMANTIC_THRESHOLD is not None else []
    if not lines:
        return matches

    scores = line_skill_scores(lines, embedder)[SEMANTIC_SCORE]
    for column, skill in enumerate(embedder.skill_names):
        best = int(np.argmax(scores[:, column]))
        if skill not in found and scores[best, column] >= SEMANTIC_THRESHOLD:
            matches.append({"skill": skill, "evidence": evidence_text(lines[best]), "method": "semantic"})
    return matches
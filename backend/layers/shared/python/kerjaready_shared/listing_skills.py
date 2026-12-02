import re
from pathlib import Path

from kerjaready_shared.skill_matching import find_skills, load_vocabulary

VOCABULARY = load_vocabulary(Path(__file__).with_name("skill_vocabulary.csv"))

BULLETS = re.compile(r"[•●▪◦‣∙·]")
LEADING_MARK = re.compile(r"^[-*–]\s+")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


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

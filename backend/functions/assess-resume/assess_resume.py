# Extract text and links from resume PDFs, rate resumes, or match their skills.

import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path
import boto3
import rate_language_quality as language_quality
from check_resume_link import apply_link_check
from onnx_rating_model import OnnxRatingModel
from match_resume_skills import match_resume_skills
from read_resume_pdf import UnreadablePdf, read_resume_pdf
from skill_embedding_model import SkillEmbeddingModel
from skill_matching import load_implications, load_vocabulary

MODEL_DIR = Path(os.environ.get("MODEL_DIR", Path(__file__).resolve().parent / "model"))
SKILL_EMBEDDING_DIR = Path(os.environ.get("SKILL_EMBEDDING_DIR", Path(__file__).resolve().parent / "skill_embedding"))
LT_DIR = Path(os.environ.get("LANGUAGETOOL_DIR", "/opt/languagetool"))
LT_PORT = int(os.environ.get("LANGUAGETOOL_PORT", "8081"))
LT_BASE = f"http://localhost:{LT_PORT}/v2"
LT_START_TIMEOUT = 90

model = OnnxRatingModel(MODEL_DIR)
s3 = boto3.client("s3")
_languagetool = None
_skill_embedding = None
_vocabulary = None
_implications = None

def start_languagetool():
    # Use the bundled LanguageTool server in Lambda or the local server in development.
    global _languagetool
    jar = LT_DIR / "languagetool-server.jar"
    if not jar.exists() or (_languagetool is not None and _languagetool.poll() is None):
        return
    _languagetool = subprocess.Popen(
        ["java", "-Xmx1g", "-Duser.home=/tmp", "-cp", str(jar), "org.languagetool.server.HTTPServer", "--port", str(LT_PORT)],
        cwd="/tmp", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def wait_for_languagetool(timeout=LT_START_TIMEOUT):
    deadline = time.time() + timeout
    while True:
        try:
            urllib.request.urlopen(f"{LT_BASE}/languages", timeout=2)
            return
        except OSError:
            if time.time() > deadline:
                raise RuntimeError(f"LanguageTool did not answer on port {LT_PORT} within {timeout} s")
            time.sleep(0.5)

start_languagetool()  # Start Java in the background so Lambda initialization can continue.


def get_skill_embedding():
    # Load embeddings on first use to stay within Lambda's initialization limit.
    global _skill_embedding
    if _skill_embedding is None:
        loading = time.time()
        _skill_embedding = SkillEmbeddingModel(SKILL_EMBEDDING_DIR)
        print(json.dumps({"loaded": "skill_embedding", "version": _skill_embedding.version,
                          "seconds": round(time.time() - loading, 2)}))
    return _skill_embedding


def get_vocabulary():
    # Use the vocabulary saved with the vectors so both matching methods use the same skills.
    global _vocabulary
    if _vocabulary is None:
        vocabulary = load_vocabulary(SKILL_EMBEDDING_DIR / "skill_vocabulary.csv")
        if [skill for skill, _ in vocabulary] != get_skill_embedding().skill_names:
            raise ValueError("skill_vocabulary.csv and skill_names.json list different skills")
        _vocabulary = vocabulary
    return _vocabulary


def get_implications():
    global _implications
    if _implications is None:
        names = [skill for skill, _ in get_vocabulary()]
        _implications = load_implications(SKILL_EMBEDDING_DIR / "skill_implications.csv", names)
    return _implications


def match_skills(text):
    started = time.time()
    skills = match_resume_skills(text, get_vocabulary(), get_skill_embedding(), get_implications())
    # Log match counts and timing without resume text.
    methods = [skill["method"] for skill in skills]
    print(json.dumps({"skills": {method: methods.count(method) for method in ("lexical", "implied", "semantic")},
                      "seconds": round(time.time() - started, 2)}))
    return {"skills": skills, "skill_embedding_version": get_skill_embedding().version}

def extract(bucket, key):
    started = time.time()
    data = s3.get_object(Bucket=bucket, Key=key)["Body"].read()
    try:
        text, links = read_resume_pdf(data)
    except UnreadablePdf as error:
        print(json.dumps({"read": error.reason, "seconds": round(time.time() - started, 2)}))
        return {"error": error.reason}
    # Log extraction sizes without resume text.
    print(json.dumps({"read": "ok", "characters": len(text), "links": len(links), "seconds": round(time.time() - started, 2)}))
    return {"text": text, "pdf_links": links}

def handler(event, context=None):
    event = event or {}
    if event.get("action") == "extract":
        return extract(event["bucket"], event["key"])

    text = event.get("text")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("event.text must be a non-empty string with the resume text")
    if event.get("action") == "match_skills":
        return match_skills(text)
    started = time.time()

    levels = model.rate(text)
    a1, work_link = apply_link_check(levels["a1"], text, event.get("pdf_links") or [])

    start_languagetool()
    get_skill_embedding()
    wait_for_languagetool()
    b2, b2_errors = language_quality.rate_b2(text, url=f"{LT_BASE}/check")

    result = {"a1": a1, "a2": levels["a2"], "a3": levels["a3"], "b2": b2, "a1_work_link": work_link,
              "b2_errors": b2_errors, "model_version": model.version}
    # Log ratings and timing without resume text.
    print(json.dumps({"ratings": {k: result[k] for k in ("a1", "a2", "a3", "b2")}, "seconds": round(time.time() - started, 2)}))
    return result
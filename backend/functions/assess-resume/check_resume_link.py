# Raise an A1 level 2 resume to level 3 only when a link points to the work itself.

import re
from urllib.parse import urlparse

REPO_HOSTS = {"github.com", "gitlab.com", "bitbucket.org"}
DEMO_HOST_SUFFIXES = (".github.io", ".gitlab.io", ".vercel.app", ".netlify.app", ".herokuapp.com", ".streamlit.app",
                      ".onrender.com", ".pages.dev", ".web.app", ".firebaseapp.com", ".fly.dev", ".azurewebsites.net",
                      ".replit.app", ".glitch.me")
# Map each host to the path prefix that identifies a work item.
WORK_PATHS = {"huggingface.co": "spaces", "kaggle.com": "code"}
PROFILE_HOSTS = {"linkedin.com", "twitter.com", "x.com", "facebook.com", "instagram.com", "medium.com", "t.me", "wa.me"}
# An unrecognized host needs nearby text identifying the link as the candidate's work.
WORK_WORDS = re.compile(r"\b(portfolio|demo|live|deployed|hosted|built|build|developed|designed|design|created)\b", re.I)
# A bare domain needs a label because it may be a product name.
LABEL_BEFORE = re.compile(r"\b(portfolio|demo|live|website|site)\s*[:|\-]?\s*$", re.I)

URL_PATTERN = re.compile(
    r"(?<![@\w.])(?:https?://\S+|www\.\S+|[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|io|app|dev|org|net|my|co|ai|me|site|tech|page)(?:/\S*)?)",
    re.I)


def find_links(text):
    # Strip trailing punctuation from URL candidates.
    return [m.group(0).rstrip(".,;:)]}'\"") for m in URL_PATTERN.finditer(text or "")]


def _parts(url):
    parsed = urlparse(url if re.match(r"https?://", url, re.I) else "http://" + url)
    host = parsed.netloc.lower().split(":")[0].removeprefix("www.")
    path = [p for p in parsed.path.split("/") if p]
    return host, path


def is_work_link(url, context=""):
    bare = not re.match(r"(https?://|www\.)", url, re.I)
    host, path = _parts(url)
    if host in REPO_HOSTS:
        return len(path) >= 2  # Repository links need both an owner and a repository path.
    if host == "gist.github.com":
        return len(path) >= 2
    if host.endswith(DEMO_HOST_SUFFIXES):
        return True
    if host in WORK_PATHS:
        return len(path) >= 3 and path[0] == WORK_PATHS[host]
    if host in PROFILE_HOSTS or not host or "." not in host:
        return False
    if bare and url != url.lower():
        return False  # Exclude capitalized technology names such as ASP.NET from bare-domain matches.
    if bare and not path:
        return bool(LABEL_BEFORE.search(context))
    return bool(WORK_WORDS.search(context))


def apply_link_check(a1_level, text, pdf_links=()):
    if a1_level != 2:
        return a1_level, None
    for m in URL_PATTERN.finditer(text or ""):
        url = m.group(0).rstrip(".,;:)]}'\"")
        line_start = text.rfind("\n", 0, m.start()) + 1
        context = text[max(line_start, m.start() - 80):m.start()]
        if is_work_link(url, context):
            return 3, url
    for url in pdf_links:
        # Unlabeled PDF hyperlinks count only for recognized repository or demo hosts.
        if is_work_link(url):
            return 3, url
    return a1_level, None
import re
import sys

import pytest

from conftest import FUNCTIONS_DIR

sys.path.insert(0, str(FUNCTIONS_DIR / "send-decision-email"))
import decision_email  # noqa: E402

SITE_URL = "https://kerjaready.me"
LINK = "https://kerjaready.me/candidate/applications"
SUBJECT = "Update on your Junior Backend Developer application"
PREVIEW = "Nexa Logistics has made a decision on your application."
NOTE = "Thank you for applying. We would like to invite you to an interview next week."
REASON = (
    "Required skills for this role are not evidenced in your resume.\n\n"
    "Keep building backend projects and apply again next intake."
)
FOOTER = (
    "You’re receiving this email because you applied for a job on KerjaReady. "
    "This is an automated message, so replies aren’t read."
)
ACCEPTED_NEXT_STEP = "The recruiter will contact you at this email address about the next steps."
REJECTED_NEXT_STEP = "You can keep improving your resume and apply for other roles on KerjaReady."
DATES = "Applied 2 Dec 2026 · Decided 5 Dec 2026"


def application(**changes):
    row = {
        "status": "accepted",
        "decision_reason": NOTE,
        "applied_at": "2026-12-02T03:15:00Z",
        "decided_at": "2026-12-05T03:00:00Z",
        "title": "Junior Backend Developer",
        "location": "Selangor",
        "company_name": "Nexa Logistics",
    }
    return {**row, **changes}


def build(**changes):
    return decision_email.build_email(application(**changes), SITE_URL)


def visible(html):
    body = html.split("<body", 1)[1]
    body = re.sub(r'<div style="display:none[^>]*>.*?</div>', " ", body, flags=re.DOTALL)
    body = re.sub(r"<br>", "\n", body)
    body = re.sub(r"<[^>]+>", " ", body)
    return " ".join(body.replace("&amp;", "&").split())


def in_order(text, parts):
    positions = [text.index(part) for part in parts]
    return positions == sorted(positions)


@pytest.mark.parametrize(("status", "reason"), [("accepted", NOTE), ("rejected", REASON)])
def test_both_outcomes_have_the_same_subject_and_preview(status, reason):
    email = build(status=status, decision_reason=reason)
    assert email["subject"] == SUBJECT
    assert email["preview"] == PREVIEW
    assert f'<title>{SUBJECT}</title>' in email["html"]
    assert f'mso-hide:all;">{PREVIEW}&#847;' in email["html"]


def test_an_accepted_email_says_who_accepted_and_shows_the_note():
    email = build()
    text = visible(email["html"])

    assert in_order(text, [
        "KerjaReady", "Hello,", "Nexa Logistics has accepted your application", "Junior Backend Developer",
        "Accepted", "Nexa Logistics · Selangor", DATES, "Note from the recruiter", NOTE, ACCEPTED_NEXT_STEP,
        "View Your Applications", f"Or open this link: {LINK}", FOOTER, "KerjaReady · kerjaready.me",
    ])
    assert "Reason from the recruiter" not in text and "Not selected" not in text


def test_an_accepted_email_has_the_emerald_badge():
    html = build()["html"]
    assert 'background-color:#ecfdf5;color:#065f46;font-size:13px;line-height:15px;font-weight:bold;">Accepted</span>' in html


def test_a_rejected_email_says_not_selected_and_shows_the_reason():
    email = build(status="rejected", decision_reason=REASON)
    text = visible(email["html"])

    assert in_order(text, [
        "Hello,", "Your application was not selected", "Junior Backend Developer", "Not selected",
        "Nexa Logistics · Selangor", DATES, "Reason from the recruiter",
        "Required skills for this role are not evidenced in your resume.",
        "Keep building backend projects and apply again next intake.", REJECTED_NEXT_STEP,
        "View Your Applications", FOOTER,
    ])
    assert "has accepted" not in text and "Note from the recruiter" not in text
    assert 'background-color:#e4e4e7;color:#27272a;font-size:13px;line-height:15px;font-weight:bold;">Not selected</span>' in email["html"]


@pytest.mark.parametrize("status", ["accepted", "rejected"])
@pytest.mark.parametrize("reason", [None, "", "  \n\t "])
def test_an_empty_reason_hides_the_label_and_the_box(status, reason):
    email = build(status=status, decision_reason=reason)
    for label in ("Note from the recruiter", "Reason from the recruiter"):
        assert label not in email["html"] and label not in email["text"]
    assert "background-color:#f4f4f5;font-size:14px" not in email["html"]


def test_the_reason_is_escaped():
    reason = '<script>alert("hi")</script> & <b>Bold</b>'
    email = build(decision_reason=reason)

    assert "&lt;script&gt;alert(&quot;hi&quot;)&lt;/script&gt; &amp; &lt;b&gt;Bold&lt;/b&gt;" in email["html"]
    assert "<script" not in email["html"] and "<b>" not in email["html"]
    assert f"Note from the recruiter:\n{reason}\n" in email["text"]


def test_every_value_from_the_database_is_escaped_in_the_html():
    email = build(title="Dev <i>&</i> Ops", company_name='A&B "Labs" <x>', location="<Selangor>")
    html = email["html"]

    assert "<i>" not in html and "<x>" not in html and "<Selangor>" not in html
    assert "<title>Update on your Dev &lt;i&gt;&amp;&lt;/i&gt; Ops application</title>" in html
    assert "A&amp;B &quot;Labs&quot; &lt;x&gt; has made a decision on your application." in html
    assert "A&amp;B &quot;Labs&quot; &lt;x&gt; has accepted your application</h1>" in html
    assert "A&amp;B &quot;Labs&quot; &lt;x&gt; · &lt;Selangor&gt;</div>" in html
    assert email["subject"] == "Update on your Dev <i>&</i> Ops application"


def test_the_subject_is_one_line_whatever_the_title_holds():
    email = build(title="  Junior\r\nBackend \t Developer ")
    assert email["subject"] == SUBJECT


def test_line_breaks_in_the_reason_are_kept():
    for reason in (REASON, REASON.replace("\n", "\r\n")):
        email = build(status="rejected", decision_reason=reason)
        assert (
            "Required skills for this role are not evidenced in your resume.<br><br>"
            "Keep building backend projects and apply again next intake.</div>"
        ) in email["html"]
        assert f"Reason from the recruiter:\n{REASON}\n" in email["text"]


@pytest.mark.parametrize(
    ("moment", "shown"),
    [
        ("2026-12-01T15:59:59Z", "1 Dec 2026"),
        ("2026-12-01T16:00:00Z", "2 Dec 2026"),
        ("2026-12-31T16:30:00Z", "1 Jan 2027"),
        ("2026-06-09T00:00:00Z", "9 Jun 2026"),
    ],
)
def test_dates_are_shown_in_malaysia_time(moment, shown):
    email = build(applied_at=moment, decided_at=moment)
    assert f"Applied {shown} · Decided {shown}" in email["html"]
    assert f"Applied {shown} · Decided {shown}" in email["text"]


def test_the_text_version_has_the_same_content_without_markup():
    email = build(status="rejected", decision_reason=REASON)
    assert email["text"] == (
        "KerjaReady\n\n"
        "Hello,\n\n"
        "Your application was not selected\n\n"
        "Junior Backend Developer\n"
        "Nexa Logistics · Selangor\n"
        f"{DATES}\n"
        "Status: Not selected\n\n"
        f"Reason from the recruiter:\n{REASON}\n\n"
        f"{REJECTED_NEXT_STEP}\n\n"
        f"View Your Applications: {LINK}\n\n"
        f"{FOOTER}\n"
        "KerjaReady · kerjaready.me\n"
    )


def test_the_text_version_of_an_accepted_email_without_a_note():
    text = build(decision_reason=None)["text"]
    assert "Nexa Logistics has accepted your application\n\n" in text
    assert f"Status: Accepted\n\n{ACCEPTED_NEXT_STEP}\n\n" in text
    assert "<" not in text and ">" not in text


def test_the_greeting_never_uses_a_name():
    email = build(full_name="Nurul Aina binti Rahman")
    assert "Hello,</td>" in email["html"] and email["text"].startswith("KerjaReady\n\nHello,\n\n")
    assert "Nurul" not in email["html"] + email["text"]


def test_nothing_from_the_resume_score_or_ratings_reaches_the_email():
    private = {
        "match_score": "87.50",
        "a1_rating": "Rating 4 of 5",
        "file_name": "Nurul_Aina_Resume_v3.pdf",
        "full_name": "Nurul Aina binti Rahman",
        "email": "nurul.aina@example.com",
        "resume_text": "Campus Food Ordering API built with FastAPI",
        "insight": "Private insight sentence",
    }
    email = build(**private)
    everything = email["subject"] + email["preview"] + email["html"] + email["text"]
    for value in private.values():
        assert value not in everything


def test_the_builder_reads_only_the_fields_it_shows():
    source = (FUNCTIONS_DIR / "send-decision-email" / "decision_email.py").read_text(encoding="utf-8")
    fields = set(re.findall(r'row\[["\'](\w+)["\']\]|row\.get\(["\'](\w+)["\']\)', source))
    assert {name for pair in fields for name in pair if name} == {
        "status", "title", "company_name", "location", "applied_at", "decided_at", "decision_reason",
    }


def test_the_html_has_no_images_scripts_or_outside_links():
    html = build()["html"]
    for tag in ("<img", "<script", "<link", "src=", "<iframe", "<form", "url("):
        assert tag not in html
    assert re.findall(r'href="([^"]*)"', html) == [LINK, LINK]
    assert set(re.findall(r"https?://[^\s\"<]+", html)) == {LINK}


def test_the_html_is_a_600px_table_layout_in_arial():
    html = build()["html"]
    assert html.startswith("<!DOCTYPE html>\n<html lang=\"en\">")
    assert '<table role="presentation" width="600"' in html and "max-width:600px" in html
    assert "font-family:Arial, Helvetica, sans-serif" in html
    assert "<style" not in html and "class=" not in html

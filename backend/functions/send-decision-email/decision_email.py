from datetime import datetime, timedelta, timezone
from html import escape

ACCEPTED = "accepted"
APPLICATIONS_PATH = "/candidate/applications"
MALAYSIA = timezone(timedelta(hours=8))
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
BUTTON = "View Your Applications"
FOOTER = (
    "You’re receiving this email because you applied for a job on KerjaReady. "
    "This is an automated message, so replies aren’t read."
)
SIGN_OFF = "KerjaReady · kerjaready.me"
PREVIEW_SPACER = "&#847;&zwnj;&nbsp;" * 60
TEXT = "#18181b"
MUTED = "#52525b"
BORDER = "#e4e4e7"
SUBTLE = "#f4f4f5"
PRIMARY = "#047857"

OUTCOMES = {
    "accepted": {
        "badge": "Accepted",
        "badge_text": "#065f46",
        "badge_background": "#ecfdf5",
        "reason_label": "Note from the recruiter",
        "next_step": "The recruiter will contact you at this email address about the next steps.",
    },
    "rejected": {
        "badge": "Not selected",
        "badge_text": "#27272a",
        "badge_background": "#e4e4e7",
        "reason_label": "Reason from the recruiter",
        "next_step": "You can keep improving your resume and apply for other roles on KerjaReady.",
    },
}


def one_line(value):
    return " ".join(str(value).split())


def malaysia_date(value):
    moment = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).astimezone(MALAYSIA)
    return f"{moment.day} {MONTHS[moment.month - 1]} {moment.year}"


def reason_text(value):
    if not isinstance(value, str) or not value.strip():
        return None
    return value.replace("\r\n", "\n").replace("\r", "\n").strip()


def email_content(row, site_url):
    outcome = OUTCOMES[row["status"]]
    title = one_line(row["title"])
    company = one_line(row["company_name"])
    if row["status"] == ACCEPTED:
        headline = f"{company} has accepted your application"
    else:
        headline = "Your application was not selected"
    return {
        **outcome,
        "subject": f"Update on your {title} application",
        "preview": f"{company} has made a decision on your application.",
        "headline": headline,
        "title": title,
        "listing": f"{company} · {one_line(row['location'])}",
        "dates": f"Applied {malaysia_date(row['applied_at'])} · Decided {malaysia_date(row['decided_at'])}",
        "reason": reason_text(row.get("decision_reason")),
        "link": f"{site_url}{APPLICATIONS_PATH}",
    }


def reason_html(content):
    if content["reason"] is None:
        return ""
    reason = escape(content["reason"]).replace("\n", "<br>")
    return f"""
<tr>
<td style="padding:16px 39px 0;">
<p style="margin:0 0 6px;font-size:14px;line-height:18px;font-weight:bold;color:{TEXT};">{escape(content["reason_label"])}</p>
<div style="padding:12px 16px;border-radius:8px;background-color:{SUBTLE};font-size:14px;line-height:22px;color:{TEXT};">{reason}</div>
</td>
</tr>"""


def html_body(content):
    link = escape(content["link"])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<meta name="supported-color-schemes" content="light">
<title>{escape(content["subject"])}</title>
</head>
<body style="margin:0;padding:0;background-color:{SUBTLE};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;mso-hide:all;">{escape(content["preview"])}{PREVIEW_SPACER}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{SUBTLE}" style="background-color:{SUBTLE};">
<tr>
<td align="center" style="padding:32px 0;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" bgcolor="#ffffff" style="width:100%;max-width:600px;background-color:#ffffff;border:1px solid {BORDER};border-top:4px solid {PRIMARY};border-radius:8px;font-family:Arial, Helvetica, sans-serif;color:{TEXT};">
<tr>
<td style="padding:28px 39px 0;font-size:20px;line-height:24px;font-weight:bold;color:{TEXT};">KerjaReady</td>
</tr>
<tr>
<td style="padding:24px 39px 0;font-size:15px;line-height:24px;color:{TEXT};">Hello,</td>
</tr>
<tr>
<td style="padding:16px 39px 0;">
<h1 style="margin:0;font-family:Arial, Helvetica, sans-serif;font-size:22px;line-height:30px;font-weight:bold;color:{TEXT};">{escape(content["headline"])}</h1>
</td>
</tr>
<tr>
<td style="padding:16px 39px 0;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border:1px solid {BORDER};border-radius:8px;">
<tr>
<td style="padding:13px 18px 14px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
<tr>
<td style="font-size:16px;line-height:22px;font-weight:bold;color:{TEXT};vertical-align:top;">{escape(content["title"])}</td>
<td align="right" style="padding-left:12px;white-space:nowrap;vertical-align:top;"><span style="display:inline-block;padding:3px 10px;border-radius:6px;background-color:{content["badge_background"]};color:{content["badge_text"]};font-size:13px;line-height:15px;font-weight:bold;">{escape(content["badge"])}</span></td>
</tr>
</table>
<div style="font-size:14px;line-height:20px;color:{MUTED};">{escape(content["listing"])}</div>
<div style="font-size:13px;line-height:20px;color:{MUTED};">{escape(content["dates"])}</div>
</td>
</tr>
</table>
</td>
</tr>{reason_html(content)}
<tr>
<td style="padding:16px 39px 0;font-size:15px;line-height:24px;color:{TEXT};">{escape(content["next_step"])}</td>
</tr>
<tr>
<td style="padding:20px 39px 0;">
<table role="presentation" cellpadding="0" cellspacing="0" border="0">
<tr>
<td bgcolor="{PRIMARY}" style="border-radius:8px;background-color:{PRIMARY};"><a href="{link}" style="display:inline-block;padding:12px 22px;border-radius:8px;font-size:15px;line-height:17px;font-weight:bold;color:#ffffff;text-decoration:none;">{BUTTON}</a></td>
</tr>
</table>
</td>
</tr>
<tr>
<td style="padding:24px 39px 30px;font-size:13px;line-height:18px;color:{MUTED};">Or open this link: <a href="{link}" style="color:{PRIMARY};text-decoration:underline;">{link}</a></td>
</tr>
<tr>
<td style="padding:20px 39px 28px;border-top:1px solid {BORDER};font-size:12px;line-height:19px;color:{MUTED};">{escape(FOOTER)}<br>{escape(SIGN_OFF)}</td>
</tr>
</table>
</td>
</tr>
</table>
</body>
</html>
"""


def text_body(content):
    parts = [
        "KerjaReady",
        "Hello,",
        content["headline"],
        "\n".join([content["title"], content["listing"], content["dates"], f"Status: {content['badge']}"]),
    ]
    if content["reason"] is not None:
        parts.append(f"{content['reason_label']}:\n{content['reason']}")
    parts += [
        content["next_step"],
        f"{BUTTON}: {content['link']}",
        f"{FOOTER}\n{SIGN_OFF}",
    ]
    return "\n\n".join(parts) + "\n"


def build_email(row, site_url):
    content = email_content(row, site_url)
    return {
        "subject": content["subject"],
        "preview": content["preview"],
        "html": html_body(content),
        "text": text_body(content),
    }

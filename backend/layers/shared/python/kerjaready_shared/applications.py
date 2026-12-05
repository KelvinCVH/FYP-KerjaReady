from kerjaready_shared.listing_validation import parse_id

SUBMITTED = "submitted"
DECISIONS = ("accepted", "rejected")
NOT_FOUND = {"message": "We couldn't find this application."}


def path_application_id(event):
    return parse_id((event.get("pathParameters") or {}).get("application_id"))


def own_application(row):
    status = row.get("application_status")
    if status is None:
        return None
    return {"applied_at": row.get("applied_at"), "status": status}

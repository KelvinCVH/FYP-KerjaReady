def own_application(row):
    status = row.get("application_status")
    if status is None:
        return None
    return {"applied_at": row.get("applied_at"), "status": status}

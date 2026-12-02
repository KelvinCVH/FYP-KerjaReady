from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_validation import NOT_FOUND, long, path_listing_id, text

CLOSE_LISTING = """
UPDATE job_listings SET status = 'closed'
WHERE listing_id = :listing_id AND recruiter_id = CAST(:user_id AS uuid)
RETURNING listing_id
"""


@api_handler
def handler(event, user):
    listing_id = path_listing_id(event)
    if listing_id is None:
        return 404, NOT_FOUND

    if not run_query(CLOSE_LISTING, [long("listing_id", listing_id), text("user_id", user["user_id"])]):
        return 404, NOT_FOUND
    return 200, {"listing_id": listing_id, "status": "closed"}

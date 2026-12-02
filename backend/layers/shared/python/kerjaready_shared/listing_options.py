LOCATIONS = (
    "Johor",
    "Kedah",
    "Kelantan",
    "Kuala Lumpur",
    "Labuan",
    "Melaka",
    "Negeri Sembilan",
    "Pahang",
    "Penang",
    "Perak",
    "Perlis",
    "Putrajaya",
    "Sabah",
    "Sarawak",
    "Selangor",
    "Terengganu",
    "Remote",
)

EMPLOYMENT_TYPES = {
    "full_time": "Full-time",
    "part_time": "Part-time",
    "contract": "Contract",
    "internship": "Internship",
}

TITLE_MAX = 120
DESCRIPTION_MIN = 200
DESCRIPTION_MAX = 5000


def description_error(description):
    length = len(description)
    if length < DESCRIPTION_MIN:
        return f"Write at least {DESCRIPTION_MIN} characters so skills can be detected. You have {length}."
    if length > DESCRIPTION_MAX:
        return f"Shorten the description to {DESCRIPTION_MAX:,} characters or fewer. You have {length:,}."
    return None

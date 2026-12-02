import re
from pathlib import Path

from kerjaready_shared import listing_options

FRONTEND_OPTIONS = Path(__file__).resolve().parents[2] / "frontend" / "src" / "lib" / "listingOptions.ts"


def typescript_block(name):
    source = FRONTEND_OPTIONS.read_text(encoding="utf-8")
    match = re.search(rf"export const {name} = \[(.*?)\] as const;", source, re.DOTALL)
    assert match, f"{name} not found in {FRONTEND_OPTIONS.name}"
    return match.group(1)


def typescript_number(name):
    source = FRONTEND_OPTIONS.read_text(encoding="utf-8")
    return int(re.search(rf"export const {name} = (\d+);", source).group(1))


def test_the_locations_match_the_frontend_in_order():
    assert tuple(re.findall(r'"([^"]+)"', typescript_block("LOCATIONS"))) == listing_options.LOCATIONS


def test_the_employment_types_match_the_frontend_in_order():
    pairs = re.findall(r'value: "([^"]+)", label: "([^"]+)"', typescript_block("EMPLOYMENT_TYPES"))
    assert dict(pairs) == listing_options.EMPLOYMENT_TYPES
    assert [key for key, _ in pairs] == list(listing_options.EMPLOYMENT_TYPES)


def test_the_length_limits_match_the_frontend():
    assert typescript_number("TITLE_MAX") == listing_options.TITLE_MAX
    assert typescript_number("DESCRIPTION_MIN") == listing_options.DESCRIPTION_MIN
    assert typescript_number("DESCRIPTION_MAX") == listing_options.DESCRIPTION_MAX

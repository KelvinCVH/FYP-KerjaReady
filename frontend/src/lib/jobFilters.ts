import type { OpenListing } from "./listingApi";
import { formatCount } from "./listingDetails";
import { LOCATIONS } from "./listingOptions";
import type { Role } from "./profileApi";

export const ALL = "all";
export const MATCH_ON = "on";
export const BEST_MATCH = "best";
export const NEWEST = "newest";

export type RoleFilter = number | typeof ALL;

export type JobSort = typeof BEST_MATCH | typeof NEWEST;

const ROLE_ID = /^[1-9][0-9]{0,14}$/;

export function readRoleParam(value: string | null): RoleFilter | null {
  if (value === ALL) return ALL;
  return value !== null && ROLE_ID.test(value) ? Number(value) : null;
}

export function readLocationParam(value: string | null) {
  return LOCATIONS.find((location) => location === value) ?? null;
}

export function resolveRole(
  param: RoleFilter | null,
  roles: Role[] | null,
  targetRoleId: number | null | undefined,
): RoleFilter | undefined {
  if (param === ALL) return ALL;
  const known = param !== null && (roles === null || roles.some((role) => role.role_id === param));
  if (known) return param;
  if (targetRoleId === undefined) return undefined;
  return targetRoleId ?? ALL;
}

export function readMatchParam(value: string | null) {
  return value === MATCH_ON;
}

export function readSortParam(value: string | null): JobSort {
  return value === BEST_MATCH ? BEST_MATCH : NEWEST;
}

export function sortListings(listings: OpenListing[], sort: JobSort) {
  if (sort === NEWEST) return listings;
  return [...listings].sort((a, b) => (b.match?.percent ?? -1) - (a.match?.percent ?? -1));
}

export function resultsText(count: number, roleTitle: string | null, location: string | null, bestFirst = false) {
  const jobs = `${formatCount(count)} open ${count === 1 ? "job" : "jobs"}`;
  const order = bestFirst && count >= 2 ? ", best match first" : "";
  return `${jobs}${roleTitle ? ` for ${roleTitle}` : ""}${location ? ` in ${location}` : ""}${order}`;
}

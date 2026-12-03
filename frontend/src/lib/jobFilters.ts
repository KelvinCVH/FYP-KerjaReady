import { formatCount } from "./listingDetails";
import { LOCATIONS } from "./listingOptions";
import type { Role } from "./profileApi";

export const ALL = "all";

export type RoleFilter = number | typeof ALL;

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

export function resultsText(count: number, roleTitle: string | null, location: string | null) {
  const jobs = `${formatCount(count)} open ${count === 1 ? "job" : "jobs"}`;
  return `${jobs}${roleTitle ? ` for ${roleTitle}` : ""}${location ? ` in ${location}` : ""}`;
}

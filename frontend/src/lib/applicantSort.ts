import type { Applicant } from "./listingApi";

export const DATE_APPLIED = "date";
export const MATCH_SCORE = "match";

export type ApplicantSort = typeof DATE_APPLIED | typeof MATCH_SCORE;

function byDateApplied(a: Applicant, b: Applicant) {
  if (a.applied_at !== b.applied_at) return a.applied_at < b.applied_at ? -1 : 1;
  return a.application_id - b.application_id;
}

function byMatchScore(a: Applicant, b: Applicant) {
  return b.match.percent - a.match.percent || byDateApplied(a, b);
}

export function readApplicantSort(value: string): ApplicantSort {
  return value === MATCH_SCORE ? MATCH_SCORE : DATE_APPLIED;
}

export function sortApplicants(applicants: Applicant[], sort: ApplicantSort) {
  return [...applicants].sort(sort === MATCH_SCORE ? byMatchScore : byDateApplied);
}

export function sortLabel(sort: ApplicantSort) {
  return sort === MATCH_SCORE ? "By match score" : "By date applied";
}

export function orderText(sort: ApplicantSort) {
  return sort === MATCH_SCORE ? "highest match score first" : "earliest first";
}

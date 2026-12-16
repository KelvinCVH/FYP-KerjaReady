import type { Applicant } from "./listingApi";

export const DATE_APPLIED = "date";

export const APPLICANT_SORT_OPTIONS = {
  [DATE_APPLIED]: { label: "Date Applied", viewerLabel: "By date applied" },
  match: { label: "Match Score", viewerLabel: "By match score" },
  "top-5": { label: "Top 5 by Match", viewerLabel: "Top 5 by match score", limit: 5 },
  "top-10": { label: "Top 10 by Match", viewerLabel: "Top 10 by match score", limit: 10 },
};

export type ApplicantSort = keyof typeof APPLICANT_SORT_OPTIONS;

function byDateApplied(a: Applicant, b: Applicant) {
  if (a.applied_at !== b.applied_at) return a.applied_at < b.applied_at ? -1 : 1;
  return a.application_id - b.application_id;
}

function byMatchScore(a: Applicant, b: Applicant) {
  return b.match.percent - a.match.percent || byDateApplied(a, b);
}

export function readApplicantSort(value: string): ApplicantSort {
  return Object.hasOwn(APPLICANT_SORT_OPTIONS, value) ? (value as ApplicantSort) : DATE_APPLIED;
}

export function sortApplicants(applicants: Applicant[], sort: ApplicantSort) {
  const sorted = [...applicants].sort(sort === DATE_APPLIED ? byDateApplied : byMatchScore);
  const option = APPLICANT_SORT_OPTIONS[sort];
  return "limit" in option ? sorted.slice(0, option.limit) : sorted;
}

export function sortLabel(sort: ApplicantSort) {
  return APPLICANT_SORT_OPTIONS[sort].viewerLabel;
}

export function orderText(sort: ApplicantSort) {
  return sort === DATE_APPLIED ? "earliest first" : "highest match score first";
}

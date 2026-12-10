import type {
  Applicant,
  ApplicationStatus,
  CandidateApplication,
  ListingWithApplicants,
  OpenListing,
} from "./listingApi";
import { formatCount } from "./listingDetails";
import { countInLastDays, countPerDay, lastLocalDays } from "./localDays";
import type { Roadmap } from "./roadmapApi";
import type { SkillGap } from "./skillGapApi";

// The counts and chart data on the dashboards (KR-240). Each matches the page its section links to.

export const RECENT_DAYS = 7;
export const CHART_DAYS = 14;
const TOP_SKILLS = 8;
const NEWEST_LISTINGS = 3;
const LISTINGS_SHOWN = 6;
const LATEST_APPLICANTS = 5;

// "1 applicant", "3 applicants"
export function plural(count: number, one: string, many: string) {
  return `${formatCount(count)} ${count === 1 ? one : many}`;
}

export type StatusCounts = Record<ApplicationStatus, number>;

export function countStatuses(items: { status: ApplicationStatus }[]) {
  const counts: StatusCounts = { submitted: 0, accepted: 0, rejected: 0 };
  for (const item of items) counts[item.status] += 1;
  return counts;
}

export type TopSkill = { id: number; name: string; share: number; percent: number; evidenced: boolean };

// The skills in the most postings, evidenced and not together. The percentage is rounded as on the Skill Gap page.
export function topSkills({ evidenced, not_evidenced }: SkillGap): TopSkill[] {
  return [
    ...evidenced.map((skill) => ({ skill, evidenced: true })),
    ...not_evidenced.map((skill) => ({ skill, evidenced: false })),
  ]
    .sort((a, b) => b.skill.demand_share - a.skill.demand_share || a.skill.name.localeCompare(b.skill.name, "en-MY"))
    .slice(0, TOP_SKILLS)
    .map(({ skill, evidenced: shown }) => ({
      id: skill.skill_id,
      name: skill.name,
      share: skill.demand_share,
      percent: Math.round(skill.demand_share * 100),
      evidenced: shown,
    }));
}

// Skills done, out of the roadmap's skills that can be marked, as on the Roadmap page. next is the first not done.
export function roadmapProgress(roadmap: Roadmap) {
  const markable = roadmap.skill_milestones.filter((milestone) => milestone.skill_id !== null);
  return {
    done: markable.filter((milestone) => milestone.done).length,
    total: markable.length,
    next: markable.find((milestone) => !milestone.done) ?? null,
  };
}

// The open listings for a role. The API lists newest first, and role titles are unique.
export function roleListings(listings: OpenListing[], roleTitle: string, today: Date) {
  const open = listings.filter((listing) => listing.role_title === roleTitle);
  return {
    open: open.length,
    recent: countInLastDays(open.map((listing) => listing.posted_at), RECENT_DAYS, today),
    applied: open.filter((listing) => listing.application !== null).length,
    newest: open.slice(0, NEWEST_LISTINGS),
  };
}

// The application decided most recently, or null when none has been
export function latestDecision(applications: CandidateApplication[]) {
  let latest: (CandidateApplication & { decided_at: string }) | null = null;
  for (const application of applications) {
    const { decided_at } = application;
    if (application.status === "submitted" || decided_at === null) continue;
    if (latest === null || decided_at > latest.decided_at) latest = { ...application, decided_at };
  }
  return latest;
}

export function allApplicants(listings: ListingWithApplicants[]) {
  return listings.flatMap((listing) => listing.applicants);
}

// The summary tiles' applicant numbers
export function applicantSummary(listings: ListingWithApplicants[], today: Date) {
  const applicants = allApplicants(listings);
  return {
    total: applicants.length,
    recent: countInLastDays(applicants.map((applicant) => applicant.applied_at), RECENT_DAYS, today),
    counts: countStatuses(applicants),
    awaitingListings: listings.filter((listing) => listing.applicants.some(({ status }) => status === "submitted")).length,
  };
}

// The newest listings with at least one applicant, in the API's order (newest first), and how many there are in all
export function applicantsByListing(listings: ListingWithApplicants[]) {
  const withApplicants = listings.filter((listing) => listing.applicants.length > 0);
  const rows = withApplicants.slice(0, LISTINGS_SHOWN).map((listing) => ({
    listing,
    total: listing.applicants.length,
    counts: countStatuses(listing.applicants),
  }));
  return { rows, total: withApplicants.length, largest: Math.max(0, ...rows.map((row) => row.total)) };
}

export type ListedApplicant = { applicant: Applicant; listingTitle: string };

// The newest applicants across every listing. Never sorted by score.
export function latestApplicants(listings: ListingWithApplicants[]): ListedApplicant[] {
  return listings
    .flatMap((listing) => listing.applicants.map((applicant) => ({ applicant, listingTitle: listing.title })))
    .sort(({ applicant: a }, { applicant: b }) => {
      if (a.applied_at !== b.applied_at) return a.applied_at < b.applied_at ? 1 : -1;
      return b.application_id - a.application_id;
    })
    .slice(0, LATEST_APPLICANTS);
}

// Applications received on each of the last 14 days. peakIndex is the latest day with the most, or null when all are 0.
export function applicationsPerDay(listings: ListingWithApplicants[], today: Date) {
  const days = lastLocalDays(CHART_DAYS, today);
  const counts = countPerDay(allApplicants(listings).map((applicant) => applicant.applied_at), days);
  const peak = Math.max(...counts);
  return {
    days: days.map((date, index) => ({ date, count: counts[index] })),
    total: counts.reduce((sum, count) => sum + count, 0),
    peak,
    peakIndex: peak > 0 ? counts.lastIndexOf(peak) : null,
  };
}

// Whole-number y ticks from 0 to at least 3 and the peak: every number up to 4, then at most 5 ticks
export function axisTicks(peak: number) {
  const max = Math.max(3, peak);
  const step = max <= 4 ? 1 : Math.ceil(max / 4);
  return Array.from({ length: Math.ceil(max / step) + 1 }, (_, index) => index * step);
}

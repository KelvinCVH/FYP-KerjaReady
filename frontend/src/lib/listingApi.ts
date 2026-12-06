import { apiGet, apiSend } from "./apiClient";
import type { MatchMethod } from "./skillGapApi";

export type Skill = { skill_id: number; name: string };

export type DetectedSkill = Skill & { line: string };

export type ListingSkill = Skill & { line: string | null };

export type ListingStatus = "open" | "closed";

export type ListingInput = {
  title: string;
  role_id: number;
  location: string;
  employment_type: string;
  description: string;
  skill_ids: number[];
};

export type ListingSummary = {
  listing_id: number;
  title: string;
  role_title: string;
  location: string;
  employment_type: string;
  status: ListingStatus;
  posted_at: string;
  applicant_count: number;
  description: string;
  skills: string[];
};

export type ListingToEdit = {
  listing_id: number;
  title: string;
  role_id: number;
  location: string;
  employment_type: string;
  description: string;
  status: ListingStatus;
  applicant_count: number;
  skills_locked: boolean;
  skills: ListingSkill[];
};

export type MatchScore = {
  percent: number;
  evidenced_count: number;
  required_count: number;
};

export type AssessedResume = {
  file_name: string;
  assessed_at: string;
};

export type ApplicationStatus = "submitted" | "accepted" | "rejected";

export type Application = {
  applied_at: string;
  status: ApplicationStatus;
};

export type SentApplication = {
  application_id: number;
  applied_at: string;
};

export type SubmittedResume = {
  resume_id: number;
  file_name: string;
};

export type CandidateApplication = {
  listing_id: number;
  title: string;
  company_name: string;
  role_title: string;
  listing_open: boolean;
  applied_at: string;
  status: ApplicationStatus;
  decided_at: string | null;
  decision_reason: string | null;
  resume: SubmittedResume;
};

export type InsightSentence = {
  text: string;
  evidenced_skills: string[];
  not_evidenced_skills: string[];
};

export type ApplicantInsight =
  | { status: "none" | "running" | "failed" }
  | {
      status: "done";
      sentences: InsightSentence[];
      model_id: string | null;
      prompt_version: string | null;
      written_at: string | null;
    };

export type Applicant = {
  application_id: number;
  candidate_name: string;
  candidate_email: string;
  applied_at: string;
  status: ApplicationStatus;
  decided_at: string | null;
  match: MatchScore;
  resume_file_name: string;
  insight: ApplicantInsight;
  skills_matched_at: string | null;
};

export type ListingWithApplicants = {
  listing_id: number;
  title: string;
  role_title: string;
  location: string;
  employment_type: string;
  status: ListingStatus;
  posted_at: string;
  applicants: Applicant[];
};

export type ApplicationResume = {
  url: string;
  file_name: string;
};

export type EvidencedRequirement = {
  name: string;
  evidence: string;
  match_method: MatchMethod;
};

export type ApplicationRequirements = {
  evidenced: EvidencedRequirement[];
  not_evidenced: { name: string }[];
  match: MatchScore;
};

export type Decision =
  | { decision: "accepted"; note: string }
  | { decision: "rejected"; reason_id: number; note: string };

export type DecisionResult = {
  status: Exclude<ApplicationStatus, "submitted">;
  decided_at: string;
};

export type OpenListing = {
  listing_id: number;
  title: string;
  company_name: string;
  role_title: string;
  location: string;
  employment_type: string;
  posted_at: string;
  application: Application | null;
  match?: MatchScore;
};

export type OpenListingDetail = OpenListing & {
  description: string;
  skills: string[];
  evidenced_skills?: string[];
  not_evidenced_skills?: string[];
};

export type OpenListings = {
  listings: OpenListing[];
  resume: AssessedResume | null;
};

export type OpenListingWithResume = {
  listing: OpenListingDetail;
  resume: AssessedResume | null;
};

export type OpenListingQuery = {
  roleId: number | null;
  location: string | null;
  match: boolean;
};

const LISTING_ID = /^[1-9][0-9]{0,17}$/;

export function isListingId(text: string) {
  return LISTING_ID.test(text);
}

export async function getSkills() {
  const { skills } = await apiGet<{ skills: Skill[] }>("/skills");
  return skills;
}

export async function detectListingSkills(description: string) {
  const { skills } = await apiSend<{ skills: DetectedSkill[] }>("POST", "/recruiter/listings/detect-skills", {
    description,
  });
  return skills;
}

export async function createListing(listing: ListingInput) {
  const { listing_id } = await apiSend<{ listing_id: number }>("POST", "/recruiter/listings", listing);
  return listing_id;
}

export async function getListings() {
  const { listings } = await apiGet<{ listings: ListingSummary[] }>("/recruiter/listings");
  return listings;
}

export async function getListing(listingId: string) {
  const { listing } = await apiGet<{ listing: ListingToEdit }>(`/recruiter/listings/${listingId}`);
  return listing;
}

export async function updateListing(listingId: number, listing: ListingInput) {
  await apiSend<{ listing_id: number }>("PUT", `/recruiter/listings/${listingId}`, listing);
}

export async function closeListing(listingId: number) {
  await apiSend<{ listing_id: number; status: ListingStatus }>("POST", `/recruiter/listings/${listingId}/close`);
}

export async function getOpenListings({ roleId, location, match }: OpenListingQuery) {
  const query = [
    roleId === null ? null : `role_id=${roleId}`,
    location === null ? null : `location=${encodeURIComponent(location)}`,
    match ? "match=true" : null,
  ].filter(Boolean);
  const path = query.length > 0 ? `/candidate/listings?${query.join("&")}` : "/candidate/listings";
  return apiGet<OpenListings>(path);
}

export async function getOpenListing(listingId: string, match: boolean) {
  return apiGet<OpenListingWithResume>(`/candidate/listings/${listingId}${match ? "?match=true" : ""}`);
}

export async function applyToListing(listingId: number) {
  return apiSend<SentApplication>("POST", `/candidate/listings/${listingId}/apply`);
}

export async function getApplications() {
  const { applications } = await apiGet<{ applications: CandidateApplication[] }>("/candidate/applications");
  return applications;
}

export async function getRecruiterApplications() {
  const { listings } = await apiGet<{ listings: ListingWithApplicants[] }>("/recruiter/applications");
  return listings;
}

export async function getApplicationResume(applicationId: number) {
  return apiGet<ApplicationResume>(`/recruiter/applications/${applicationId}/resume`);
}

export async function getApplicationRequirements(applicationId: number) {
  return apiGet<ApplicationRequirements>(`/recruiter/applications/${applicationId}/requirements`);
}

export async function decideApplication(applicationId: number, decision: Decision) {
  return apiSend<DecisionResult>("POST", `/recruiter/applications/${applicationId}/decision`, decision);
}

export async function startInsight(applicationId: number) {
  return apiSend<{ insight: ApplicantInsight }>("POST", `/recruiter/applications/${applicationId}/insight`);
}

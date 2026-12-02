import { apiGet, apiSend } from "./apiClient";

export type Skill = { skill_id: number; name: string };

export type DetectedSkill = Skill & { line: string };

export type NewListing = {
  title: string;
  role_id: number;
  location: string;
  employment_type: string;
  description: string;
  skill_ids: number[];
};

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

export async function createListing(listing: NewListing) {
  const { listing_id } = await apiSend<{ listing_id: number }>("POST", "/recruiter/listings", listing);
  return listing_id;
}

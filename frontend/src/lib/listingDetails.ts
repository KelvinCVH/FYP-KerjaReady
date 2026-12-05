import type { MatchScore } from "./listingApi";
import { DESCRIPTION_MAX, DESCRIPTION_MIN, EMPLOYMENT_TYPES, LOCATIONS, TITLE_MAX } from "./listingOptions";

export type ListingDetails = {
  title: string;
  roleId: string;
  location: string;
  employmentType: string;
  description: string;
};

export type ListingField = keyof ListingDetails;

export type ListingErrors = Partial<Record<ListingField, string>>;

export const FIELD_ORDER: ListingField[] = ["title", "roleId", "location", "employmentType", "description"];

export const EMPTY_DETAILS: ListingDetails = {
  title: "",
  roleId: "",
  location: "",
  employmentType: "",
  description: "",
};

const numberFormat = new Intl.NumberFormat("en-MY");
const percentFormat = new Intl.NumberFormat("en-MY", { style: "percent" });

export function characterCount(text: string) {
  return Array.from(text).length;
}

export function formatCount(count: number) {
  return numberFormat.format(count);
}

export function formatPercent(percent: number) {
  return percentFormat.format(percent / 100);
}

export function evidencedText({ evidenced_count: evidenced, required_count: required }: MatchScore) {
  return `${formatCount(evidenced)} of ${formatCount(required)} required ${required === 1 ? "skill" : "skills"} evidenced`;
}

export function descriptionError(description: string) {
  const count = characterCount(description.trim());
  if (count < DESCRIPTION_MIN) {
    return `Write at least ${DESCRIPTION_MIN} characters so skills can be detected. You have ${count}.`;
  }
  if (count > DESCRIPTION_MAX) {
    return `Shorten the description to ${formatCount(DESCRIPTION_MAX)} characters or fewer. You have ${formatCount(count)}.`;
  }
  return undefined;
}

export function validateDetails(details: ListingDetails): ListingErrors {
  const errors: ListingErrors = {};
  const title = details.title.trim();
  if (!title) errors.title = "Enter a job title.";
  else if (characterCount(title) > TITLE_MAX) errors.title = `Shorten the job title to ${TITLE_MAX} characters or fewer.`;
  if (!details.roleId) errors.roleId = "Choose the role this job belongs to.";
  if (!(LOCATIONS as readonly string[]).includes(details.location)) errors.location = "Choose a location from the list.";
  if (!EMPLOYMENT_TYPES.some((type) => type.value === details.employmentType)) {
    errors.employmentType = "Choose an employment type from the list.";
  }
  const description = descriptionError(details.description);
  if (description) errors.description = description;
  return errors;
}

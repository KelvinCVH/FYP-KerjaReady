import { useApiData } from "@/hooks/useApiData";
import { getSkills } from "@/lib/listingApi";
import { getRecruiterProfile, getRoles } from "@/lib/profileApi";

export function useListingFormData() {
  const { state: roles, retry: retryRoles } = useApiData(getRoles);
  const { state: profile } = useApiData(getRecruiterProfile);
  const { state: skillList, retry: retrySkillList } = useApiData(getSkills);
  const companyName =
    profile.status === "loading" ? undefined : profile.status === "ready" ? profile.data.company_name : null;

  return { roles, retryRoles, companyName, skillList, retrySkillList };
}

export type ListingFormData = ReturnType<typeof useListingFormData>;

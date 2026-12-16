import { apiGet, apiSend } from "./apiClient";

export type Role = { role_id: number; title: string };

export type CandidateProfile = {
  email: string;
  full_name: string;
  account_type: "candidate";
  target_role: Role | null;
};

export type RecruiterProfile = {
  email: string;
  full_name: string;
  account_type: "recruiter";
  company_name: string | null;
};

export function getCandidateProfile() {
  return apiGet<CandidateProfile>("/candidate/profile");
}

export function getRecruiterProfile() {
  return apiGet<RecruiterProfile>("/recruiter/profile");
}

export async function getRoles() {
  const { roles } = await apiGet<{ roles: Role[] }>("/roles");
  return roles;
}

export async function saveTargetRole(roleId: number | null) {
  const { target_role } = await apiSend<{ target_role: Role | null }>("PUT", "/candidate/target-role", {
    role_id: roleId,
  });
  return target_role;
}

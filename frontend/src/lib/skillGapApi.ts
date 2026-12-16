import { apiGet } from "./apiClient";

export type MatchMethod = "lexical" | "implied" | "semantic";

export type SkillGapRole = {
  role_id: number;
  title: string;
  posting_count: number;
  first_posted: string | null;
  last_posted: string | null;
};

export type SkillDemand = {
  skill_id: number;
  name: string;
  demand_share: number;
  postings: number;
};

export type EvidencedSkill = SkillDemand & { evidence: string; match_method: MatchMethod };

export type ExplanationSource = {
  posting_id: number;
  line: string;
  job_title: string;
  posted_date: string;
};

export type NotEvidencedSkill = SkillDemand & {
  why_it_matters: string | null;
  how_to_show: string | null;
  sources: ExplanationSource[];
};

export type SkillGap = {
  resume_id: number;
  target_role: SkillGapRole | null;
  evidenced: EvidencedSkill[];
  not_evidenced: NotEvidencedSkill[];
};

export function getSkillGap(resumeId: number) {
  return apiGet<SkillGap>(`/candidate/resumes/${resumeId}/skill-gap`);
}

import { apiGet, apiSend } from "./apiClient";

export type RoadmapResume = {
  resume_id: number;
  file_name: string;
  assessed_at: string;
};

export type RoadmapRole = { role_id: number; title: string; posting_count: number };

export type RoadmapRunStatus = "running" | "done" | "failed";

export type RoadmapRun = {
  run_id: number;
  status: RoadmapRunStatus;
  created_at: string;
  finished_at: string | null;
};

export type ResumeStep = {
  criterion: string;
  level: number;
  level_label: string;
  next_label: string;
  how_to_improve: string;
  example_line: string;
  linked_skills: string[];
};

export type PracticeProject = { title: string; description: string; deliverable: string };

export type SkillMilestone = {
  skill: string;
  skill_id: number | null;
  done: boolean;
  postings: number;
  role_postings: number;
  why_it_matters: string | null;
  prerequisites: string | null;
  learning_order: string | null;
  learn_after: string | null;
  objectives: string[];
  key_topics: string[];
  practice_project: PracticeProject | null;
  ready_when: string[];
  resume_line: string;
  search_terms: string[];
  source_posting_ids: number[];
};

export type Roadmap = {
  resume_steps: ResumeStep[];
  skill_milestones: SkillMilestone[];
};

export type RoadmapResponse = {
  resume: RoadmapResume | null;
  target_role: RoadmapRole | null;
  run: RoadmapRun | null;
  roadmap?: Roadmap | null;
};

export function getRoadmap() {
  return apiGet<RoadmapResponse>("/candidate/roadmap");
}

export async function startRoadmap() {
  const { run } = await apiSend<{ run: RoadmapRun }>("POST", "/candidate/roadmap");
  return run;
}

export type SkillDoneResponse = { skill_id: number; done: boolean };

export function markSkillDone(skillId: number) {
  return apiSend<SkillDoneResponse>("PUT", `/candidate/done-skills/${skillId}`);
}

export function unmarkSkillDone(skillId: number) {
  return apiSend<SkillDoneResponse>("DELETE", `/candidate/done-skills/${skillId}`);
}

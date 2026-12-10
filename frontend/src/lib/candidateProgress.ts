import type { ApiDataState } from "@/hooks/useApiData";
import { plural, roadmapProgress } from "./dashboardStats";
import { formatDate } from "./formatDate";
import type { CandidateApplication } from "./listingApi";
import { notReady, type NextStep, type NextStepState } from "./nextStep";
import type { CandidateProfile } from "./profileApi";
import { hasResults, isFinalStatus, type ResumeAssessment, type ResumeSummary } from "./resumeApi";
import type { RoadmapResponse } from "./roadmapApi";
import { postingPercent } from "./roadmapText";
import type { SkillGap } from "./skillGapApi";

export type CandidateInputs = {
  profile: ApiDataState<CandidateProfile>;
  // The newest resume, whatever its status
  latest: ApiDataState<ResumeAssessment | null>;
  // Every resume, newest first
  resumes: ApiDataState<ResumeSummary[]>;
  // Only for step 3's detail line. Loading until there is an assessed resume.
  skillGap: ApiDataState<SkillGap>;
  roadmap: ApiDataState<RoadmapResponse>;
  applications: ApiDataState<CandidateApplication[]>;
};

// The step on Your Progress a rule points at, or null for none
export type CandidateNextStep = NextStep & { step: number | null };

export type StepStatus = "done" | "next" | "todo" | "loading" | "error";
export type StepDetail = { status: "loading" } | { status: "error" } | { status: "ready"; text: string };
export type ProgressStep = { number: number; title: string; status: StepStatus; detail: StepDetail };

export type CandidateProgress = {
  next: NextStepState<CandidateNextStep>;
  steps: ProgressStep[];
  // How many steps are done: known only once every step is
  done: { status: "loading" } | { status: "error" } | { status: "ready"; count: number };
};

const PROFILE = "/candidate/profile";
const RESUME = "/candidate/resume";
const ROADMAP = "/candidate/roadmap";
const JOBS = "/candidate/jobs";
const APPLICATIONS = "/candidate/applications";

// The newest resume with a finished assessment: the one the Skill Gap page compares
export function latestAssessed(resumes: ResumeSummary[]) {
  return resumes.find((resume) => resume.status === "done") ?? null;
}

function ready(next: CandidateNextStep): NextStepState<CandidateNextStep> {
  return { status: "ready", next };
}

// The first rule that applies
function nextStep({ profile, latest, roadmap, applications }: CandidateInputs): NextStepState<CandidateNextStep> {
  if (profile.status !== "ready") return notReady(profile);
  const role = profile.data.target_role?.title;
  if (!role) {
    return ready({
      rule: 1,
      step: 1,
      title: "Choose Your Target Role",
      line: "Your skill gap, learning roadmap and job listings are all based on it.",
      button: "Choose Target Role",
      to: PROFILE,
    });
  }

  if (latest.status !== "ready") return notReady(latest);
  const resume = latest.data;
  if (!resume) {
    return ready({
      rule: 2,
      step: 2,
      title: "Upload Your Resume",
      line: `See how it rates on each criterion and which ${role} skills it evidences.`,
      button: "Upload Resume",
      to: RESUME,
    });
  }
  if (!hasResults(resume)) {
    return ready({
      rule: 3,
      step: 2,
      title: "Check Your Resume Assessment",
      line: isFinalStatus(resume.status)
        ? "The assessment of your latest resume did not finish. Open it to see what to do."
        : "Your resume is being assessed. Open it to see its progress.",
      button: "View Assessment",
      to: RESUME,
    });
  }

  if (roadmap.status !== "ready") return notReady(roadmap);
  const { run, roadmap: written } = roadmap.data;
  if (!written) {
    const running = run?.status === "running";
    let line = `Get up to six skills to work on for ${role} roles.`;
    if (running) line = "Your roadmap is being written. Open it to see its progress.";
    else if (run) line = "Your roadmap could not be written. Open it to try again.";
    return ready({
      rule: 4,
      step: 4,
      title: running ? "Check Your Learning Roadmap" : "Generate Your Learning Roadmap",
      line,
      button: "Open Roadmap",
      to: ROADMAP,
    });
  }

  if (applications.status !== "ready") return notReady(applications);
  if (applications.data.length === 0) {
    return ready({
      rule: 5,
      step: 5,
      title: "Apply to a Job",
      line: `Browse open ${role} listings and apply with your assessed resume.`,
      button: "Browse Jobs",
      to: JOBS,
    });
  }

  const skill = roadmapProgress(written).next;
  if (skill) {
    const percent = postingPercent(skill.postings, skill.role_postings);
    return ready({
      rule: 6,
      step: 4,
      title: "Continue Your Learning Roadmap",
      line: `${skill.skill} is next. It is asked for in ${percent}% of ${role} postings.`,
      button: "Open Roadmap",
      to: ROADMAP,
    });
  }

  return ready({
    rule: 7,
    step: null,
    title: "Check Your Applications",
    line: "All five steps are done. See where each application stands.",
    button: "View Applications",
    to: APPLICATIONS,
  });
}

type StepContent = { status: Exclude<StepStatus, "next">; detail: StepDetail };

function shown(done: boolean, text: string): StepContent {
  return { status: done ? "done" : "todo", detail: { status: "ready", text } };
}

// A step whose own data isn't in: no status is claimed for it
function unknown(...states: ApiDataState<unknown>[]): StepContent {
  const status = states.some((state) => state.status === "error") ? "error" : "loading";
  return { status, detail: { status } };
}

function targetRoleStep({ profile }: CandidateInputs): StepContent {
  if (profile.status !== "ready") return unknown(profile);
  const role = profile.data.target_role;
  return shown(role !== null, role?.title ?? "Not chosen yet");
}

// When the newest assessed resume was assessed. Older ones are dated only in the roadmap's answer.
function assessedDetail({ latest, roadmap }: CandidateInputs): StepDetail {
  if (latest.status === "ready" && hasResults(latest.data)) {
    return { status: "ready", text: `Assessed ${formatDate(latest.data.ratings.rated_at)}` };
  }
  if (roadmap.status === "ready" && roadmap.data.resume) {
    return { status: "ready", text: `Assessed ${formatDate(roadmap.data.resume.assessed_at)}` };
  }
  if (latest.status === "loading" || roadmap.status === "loading") return { status: "loading" };
  return { status: "ready", text: "Assessed" };
}

function resumeStep(inputs: CandidateInputs): StepContent {
  const { resumes } = inputs;
  if (resumes.status !== "ready") return unknown(resumes);
  if (latestAssessed(resumes.data)) return { status: "done", detail: assessedDetail(inputs) };
  const newest = resumes.data[0];
  if (!newest) return shown(false, "No resume yet");
  return shown(false, isFinalStatus(newest.status) ? "Not assessed" : "Being assessed");
}

function skillGapStep({ profile, resumes, skillGap }: CandidateInputs): StepContent {
  if (profile.status !== "ready" || resumes.status !== "ready") return unknown(profile, resumes);
  const hasRole = profile.data.target_role !== null;
  const hasResume = latestAssessed(resumes.data) !== null;
  if (!hasRole && !hasResume) return shown(false, "Needs a role and a resume");
  if (!hasRole) return shown(false, "Needs a target role");
  if (!hasResume) return shown(false, "Needs an assessed resume");
  // Both are there, so the step is done even if its counts can't load
  if (skillGap.status !== "ready") return { status: "done", detail: { status: skillGap.status } };
  const evidenced = skillGap.data.evidenced.length;
  const total = evidenced + skillGap.data.not_evidenced.length;
  return shown(true, total > 0 ? `${evidenced} of ${total} skills evidenced` : "No posting data yet");
}

function roadmapStep({ roadmap }: CandidateInputs): StepContent {
  if (roadmap.status !== "ready") return unknown(roadmap);
  const { resume, target_role: role, run, roadmap: written } = roadmap.data;
  if (!resume || !role) return shown(false, "Needs your skill gap");
  if (written) {
    const { done, total } = roadmapProgress(written);
    return shown(done === total, total > 0 ? `${done} of ${total} skills done` : "No skills left to build");
  }
  if (!run) return shown(false, "Not generated yet");
  return shown(false, run.status === "running" ? "Being written" : "Could not be written");
}

function applicationsStep({ applications }: CandidateInputs): StepContent {
  if (applications.status !== "ready") return unknown(applications);
  const count = applications.data.length;
  return shown(count > 0, count > 0 ? `${plural(count, "application", "applications")} sent` : "No applications yet");
}

// Your Progress: the five steps and the next one to do. Pure: it decides everything from the data it is given.
export function candidateProgress(inputs: CandidateInputs): CandidateProgress {
  const next = nextStep(inputs);
  const nextNumber = next.status === "ready" ? next.next.step : null;
  const content = [
    { title: "Choose Target Role", ...targetRoleStep(inputs) },
    { title: "Assess Your Resume", ...resumeStep(inputs) },
    { title: "Review Skill Gap", ...skillGapStep(inputs) },
    { title: "Follow Your Roadmap", ...roadmapStep(inputs) },
    { title: "Apply to Jobs", ...applicationsStep(inputs) },
  ];
  const steps = content.map((step, index): ProgressStep => {
    const number = index + 1;
    // A done step keeps its tick, so the ticks always match the count
    return { ...step, number, status: step.status === "todo" && number === nextNumber ? "next" : step.status };
  });

  let done: CandidateProgress["done"];
  if (steps.some((step) => step.status === "error")) done = { status: "error" };
  else if (steps.some((step) => step.status === "loading")) done = { status: "loading" };
  else done = { status: "ready", count: steps.filter((step) => step.status === "done").length };

  return { next, steps, done };
}

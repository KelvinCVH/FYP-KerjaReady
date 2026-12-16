import { apiGet, apiSend, ApiError } from "./apiClient";
import { RUBRIC, type CriterionKey } from "./rubric";

export type LanguageError = { text: string; rule: string; message: string };

export type ResumeRatings = Record<CriterionKey, number> & {
  a1_work_link: string | null;
  b2_errors: LanguageError[];
  model_version: string;
  rated_at: string;
};

export type AssessmentStatus = "uploaded" | "reading" | "rating" | "done" | "failed" | "timed_out";

export type FailureReason = "not_pdf" | "no_text" | "error";

export type AssessmentState = { status: AssessmentStatus; failure_reason: FailureReason | null };

export function isFinalStatus(status: AssessmentStatus) {
  return status === "done" || status === "failed" || status === "timed_out";
}

export type ResumeAssessment = {
  resume_id: number;
  file_name: string;
  status: AssessmentStatus;
  failure_reason: FailureReason | null;
  uploaded_at: string;
  view_url: string;
  ratings: ResumeRatings | null;
};

function hasValidRatings(ratings: ResumeRatings | null): ratings is ResumeRatings {
  return (
    ratings !== null &&
    RUBRIC.every(({ key }) => Number.isInteger(ratings[key]) && ratings[key] >= 0 && ratings[key] <= 3)
  );
}

export function hasResults(
  resume: ResumeAssessment | null | undefined,
): resume is ResumeAssessment & { ratings: ResumeRatings } {
  return resume?.status === "done" && hasValidRatings(resume.ratings);
}

export type ResumeSummary = {
  resume_id: number;
  file_name: string;
  uploaded_at: string;
  status: AssessmentStatus;
  failure_reason: FailureReason | null;
};

export const RESUME_LIST_LIMIT = 50;

export async function getLatestResume() {
  const { resume } = await apiGet<{ resume: ResumeAssessment | null }>("/candidate/resumes/latest");
  return resume;
}

export async function getResume(resumeId: number) {
  const { resume } = await apiGet<{ resume: ResumeAssessment }>(`/candidate/resumes/${resumeId}`);
  return resume;
}

export async function listResumes() {
  const { resumes } = await apiGet<{ resumes: ResumeSummary[] }>("/candidate/resumes");
  return resumes;
}

export function getResumeStatus(resumeId: number) {
  return apiGet<AssessmentState>(`/candidate/resumes/${resumeId}/status`);
}

export function retryResumeAssessment(resumeId: number) {
  return apiSend<AssessmentState>("POST", `/candidate/resumes/${resumeId}/retry`);
}

export type ResumeUploadTarget = { url: string; fields: Record<string, string> };

export type CreatedResume = { resume_id: number; upload: ResumeUploadTarget };

const UPLOAD_FAILED_MESSAGE = "We couldn’t upload your resume. Check your connection and try again.";

export function createResume(fileName: string) {
  return apiSend<CreatedResume>("POST", "/candidate/resumes", { file_name: fileName });
}

export async function uploadResumeFile(upload: ResumeUploadTarget, file: File, signal?: AbortSignal) {
  const form = new FormData();
  for (const [key, value] of Object.entries(upload.fields)) form.append(key, value);
  form.append("file", file);

  let response: Response;
  try {
    response = await fetch(upload.url, { method: "POST", body: form, signal });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError(0, UPLOAD_FAILED_MESSAGE);
  }
  if (!response.ok) throw new ApiError(response.status, UPLOAD_FAILED_MESSAGE);
}

import { useCallback, useEffect, useState } from "react";
import { ApiError, getApiErrorMessage } from "@/lib/apiClient";
import { getSkillGap, type SkillGap, type SkillGapRole } from "@/lib/skillGapApi";

export type SkillGapState =
  | { status: "idle" }
  | { status: "loading"; resumeId: number }
  | { status: "ready"; resumeId: number; data: SkillGap }
  | { status: "error"; resumeId: number; httpStatus: number; message: string };

export function useSkillGap(resumeId: number | null) {
  const [latest, setLatest] = useState<SkillGapState>({ status: "idle" });
  const [lastRole, setLastRole] = useState<SkillGapRole | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (resumeId === null) return;
    let active = true;
    getSkillGap(resumeId).then(
      (data) => {
        if (!active) return;
        setLatest({ status: "ready", resumeId, data });
        setLastRole(data.target_role);
      },
      (error: unknown) => {
        if (!active) return;
        const httpStatus = error instanceof ApiError ? error.status : 0;
        setLatest({ status: "error", resumeId, httpStatus, message: getApiErrorMessage(error) });
      },
    );
    return () => {
      active = false;
    };
  }, [resumeId, attempt]);

  const retry = useCallback(() => {
    if (resumeId === null) return;
    setLatest({ status: "loading", resumeId });
    setAttempt((count) => count + 1);
  }, [resumeId]);

  let state: SkillGapState;
  if (resumeId === null) state = { status: "idle" };
  else if (latest.status !== "idle" && latest.resumeId === resumeId) state = latest;
  else state = { status: "loading", resumeId };

  return { state, lastRole, retry };
}

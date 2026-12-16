import { useCallback, useEffect, useEffectEvent, useRef, useState } from "react";
import { ApiError, getApiErrorMessage } from "@/lib/apiClient";
import {
  getRoadmap,
  markSkillDone,
  startRoadmap,
  unmarkSkillDone,
  type RoadmapResponse,
  type SkillMilestone,
} from "@/lib/roadmapApi";

const POLL_MS = 3000;
const RUN_TIMEOUT_MS = 6 * 60 * 1000;

export type RoadmapLoad =
  | { status: "loading" }
  | { status: "error"; httpStatus: number; message: string }
  | { status: "ready"; data: RoadmapResponse };

export type RoadmapPhase = "no-resume" | "no-role" | "writing" | "failed" | "done";

export type StartKind = "start" | "regenerate";

export type StartError = { message: string; kind: StartKind };

function isPermanent(error: unknown) {
  return error instanceof ApiError && error.status >= 400 && error.status < 500;
}

function saveFailed(skill: string) {
  return `We couldn’t save your change to ${skill}. Check your connection, then try again.`;
}

function withSkillDone(load: RoadmapLoad, skillId: number, done: boolean): RoadmapLoad {
  if (load.status !== "ready" || !load.data.roadmap) return load;
  const { roadmap } = load.data;
  const skill_milestones = roadmap.skill_milestones.map((milestone) =>
    milestone.skill_id === skillId ? { ...milestone, done } : milestone,
  );
  return { status: "ready", data: { ...load.data, roadmap: { ...roadmap, skill_milestones } } };
}

function getPhase(data: RoadmapResponse, timedOutRunId: number | null, startError: StartError | null): RoadmapPhase {
  if (!data.resume) return "no-resume";
  if (!data.target_role) return "no-role";
  const { run } = data;
  if (!run) return startError ? "failed" : "writing";
  if (run.status === "running") return run.run_id === timedOutRunId ? "failed" : "writing";
  if (run.status === "failed") return "failed";
  return data.roadmap ? "done" : "failed";
}

export function useRoadmap() {
  const [load, setLoad] = useState<RoadmapLoad>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [timedOutRunId, setTimedOutRunId] = useState<number | null>(null);
  const [startError, setStartError] = useState<StartError | null>(null);
  const [starting, setStarting] = useState(false);
  const startingRef = useRef(false);
  const autoStartedRef = useRef(false);
  const savingRef = useRef(new Set<number>());

  useEffect(() => {
    let active = true;
    getRoadmap().then(
      (data) => {
        if (active) setLoad({ status: "ready", data });
      },
      (error: unknown) => {
        if (!active) return;
        const httpStatus = error instanceof ApiError ? error.status : 0;
        setLoad({ status: "error", httpStatus, message: getApiErrorMessage(error) });
      },
    );
    return () => {
      active = false;
    };
  }, [attempt]);

  const reload = useCallback(() => {
    setLoad({ status: "loading" });
    setAttempt((count) => count + 1);
  }, []);

  const data = load.status === "ready" ? load.data : null;
  const phase = data ? getPhase(data, timedOutRunId, startError) : null;

  const runningId =
    data?.run?.status === "running" && data.run.run_id !== timedOutRunId ? data.run.run_id : null;

  useEffect(() => {
    if (runningId === null) return;
    let active = true;
    let timer: number | undefined;

    async function check() {
      try {
        const next = await getRoadmap();
        if (!active) return;
        setLoad({ status: "ready", data: next });
        if (next.run?.status !== "running" || next.run.run_id !== runningId) return;
      } catch (error) {
        if (!active) return;
        if (isPermanent(error)) {
          const httpStatus = error instanceof ApiError ? error.status : 0;
          setLoad({ status: "error", httpStatus, message: getApiErrorMessage(error) });
          return;
        }
      }
      timer = window.setTimeout(check, POLL_MS);
    }

    timer = window.setTimeout(check, POLL_MS);
    const timeout = window.setTimeout(() => setTimedOutRunId(runningId), RUN_TIMEOUT_MS);
    return () => {
      active = false;
      window.clearTimeout(timer);
      window.clearTimeout(timeout);
    };
  }, [runningId]);

  async function start(kind: StartKind) {
    if (startingRef.current) return false;
    startingRef.current = true;
    setStarting(true);
    try {
      const run = await startRoadmap();
      setStartError(null);
      setTimedOutRunId(null);
      if (run.status === "running") {
        setLoad((current) =>
          current.status === "ready" ? { status: "ready", data: { ...current.data, run, roadmap: null } } : current,
        );
      } else {
        reload();
      }
      return true;
    } catch (error) {
      setStartError({ message: getApiErrorMessage(error), kind });
      if (error instanceof ApiError && error.status === 409) reload();
      return false;
    } finally {
      startingRef.current = false;
      setStarting(false);
    }
  }

  async function setSkillDone(milestone: SkillMilestone, done: boolean): Promise<string | null> {
    const skillId = milestone.skill_id;
    if (skillId === null || savingRef.current.has(skillId)) return null;
    savingRef.current.add(skillId);
    setLoad((current) => withSkillDone(current, skillId, done));
    try {
      await (done ? markSkillDone(skillId) : unmarkSkillDone(skillId));
      return null;
    } catch (error) {
      setLoad((current) => withSkillDone(current, skillId, !done));
      return error instanceof ApiError && error.status === 503 ? getApiErrorMessage(error) : saveFailed(milestone.skill);
    } finally {
      savingRef.current.delete(skillId);
    }
  }

  const needsFirstRun = data !== null && data.resume !== null && data.target_role !== null && data.run === null;
  const startFirstRun = useEffectEvent(() => {
    void start("start");
  });

  useEffect(() => {
    if (!needsFirstRun || autoStartedRef.current) return;
    autoStartedRef.current = true;
    startFirstRun();
  }, [needsFirstRun]);

  return { load, data, phase, start, starting, startError, reload, setSkillDone };
}

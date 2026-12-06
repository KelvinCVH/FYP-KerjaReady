import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, getApiErrorMessage } from "@/lib/apiClient";
import { startInsight, type Applicant, type ApplicantInsight, type ListingWithApplicants } from "@/lib/listingApi";

const POLL_MS = 5000;
const RUN_TIMEOUT_MS = 6 * 60 * 1000;

type Update = (listings: ListingWithApplicants[]) => ListingWithApplicants[];

function without<T>(items: ReadonlySet<T>, item: T) {
  const next = new Set(items);
  next.delete(item);
  return next;
}

function withoutKey<K, V>(items: ReadonlyMap<K, V>, key: K) {
  const next = new Map(items);
  next.delete(key);
  return next;
}

function withInsight(listings: ListingWithApplicants[], applicationId: number, insight: ApplicantInsight) {
  return listings.map((listing) => ({
    ...listing,
    applicants: listing.applicants.map((applicant) =>
      applicant.application_id === applicationId ? { ...applicant, insight } : applicant,
    ),
  }));
}

function announcementFor(applicant: Applicant, status: ApplicantInsight["status"]) {
  if (status === "done") return `The insight for ${applicant.candidate_name} is ready.`;
  if (status === "failed") return `The insight for ${applicant.candidate_name} couldn’t be written.`;
  return null;
}

export function useApplicantInsights(
  listings: ListingWithApplicants[],
  setData: (update: Update) => void,
  refresh: () => void,
) {
  const [timedOut, setTimedOut] = useState<ReadonlySet<number>>(() => new Set());
  const [pending, setPending] = useState<ReadonlySet<number>>(() => new Set());
  const [errors, setErrors] = useState<ReadonlyMap<number, string>>(() => new Map());
  const [seen, setSeen] = useState<{ key: string; statuses: ReadonlyMap<number, string> }>(() => ({
    key: "",
    statuses: new Map(),
  }));
  const [announcement, setAnnouncement] = useState("");
  const pendingRef = useRef(new Set<number>());
  const runningSince = useRef(new Map<number, number>());

  const insightOf = useCallback(
    (applicant: Applicant): ApplicantInsight =>
      applicant.insight.status === "running" && timedOut.has(applicant.application_id)
        ? { status: "failed" }
        : applicant.insight,
    [timedOut],
  );

  const applicants = listings.flatMap((listing) => listing.applicants);
  const statuses = applicants.map((applicant) => [applicant.application_id, insightOf(applicant).status] as const);
  const statusKey = statuses.map(([id, status]) => `${id}:${status}`).join(",");
  const watchKey = statuses
    .filter(([, status]) => status === "running")
    .map(([id]) => id)
    .sort((a, b) => a - b)
    .join(",");

  if (seen.key !== statusKey) {
    const messages = applicants.flatMap((applicant) => {
      if (seen.statuses.get(applicant.application_id) !== "running") return [];
      return announcementFor(applicant, insightOf(applicant).status) ?? [];
    });
    setSeen({ key: statusKey, statuses: new Map(statuses) });
    if (messages.length > 0) setAnnouncement(messages.join(" "));
  }

  useEffect(() => {
    if (watchKey === "") return;
    const ids = watchKey.split(",").map(Number);
    const now = Date.now();
    for (const id of ids) if (!runningSince.current.has(id)) runningSince.current.set(id, now);
    const deadline = Math.min(...ids.map((id) => (runningSince.current.get(id) ?? now) + RUN_TIMEOUT_MS));
    const interval = window.setInterval(refresh, POLL_MS);
    const timeout = window.setTimeout(
      () => {
        const at = Date.now();
        const expired = ids.filter((id) => (runningSince.current.get(id) ?? at) + RUN_TIMEOUT_MS <= at);
        setTimedOut((current) => new Set([...current, ...expired]));
      },
      Math.max(0, deadline - now),
    );
    return () => {
      window.clearInterval(interval);
      window.clearTimeout(timeout);
    };
  }, [watchKey, refresh]);

  const start = useCallback(
    async (applicationId: number) => {
      if (pendingRef.current.has(applicationId)) return false;
      pendingRef.current.add(applicationId);
      setPending((current) => new Set(current).add(applicationId));
      setAnnouncement("");
      setErrors((current) => withoutKey(current, applicationId));
      try {
        const { insight } = await startInsight(applicationId);
        runningSince.current.delete(applicationId);
        setTimedOut((current) => without(current, applicationId));
        setData((current) => withInsight(current, applicationId, insight));
        return true;
      } catch (error) {
        if (error instanceof ApiError && error.status === 409) {
          runningSince.current.delete(applicationId);
          setTimedOut((current) => without(current, applicationId));
          refresh();
          return true;
        }
        setErrors((current) => new Map(current).set(applicationId, getApiErrorMessage(error)));
        return false;
      } finally {
        pendingRef.current.delete(applicationId);
        setPending((current) => without(current, applicationId));
      }
    },
    [setData, refresh],
  );

  return {
    insightOf,
    start,
    isPending: (applicationId: number) => pending.has(applicationId),
    errorOf: (applicationId: number) => errors.get(applicationId) ?? null,
    announcement,
  };
}

export type ApplicantInsights = ReturnType<typeof useApplicantInsights>;

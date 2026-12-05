import { useCallback, useEffect, useState } from "react";
import { getApiErrorMessage } from "@/lib/apiClient";
import { getApplicationResume, type ApplicationResume } from "@/lib/listingApi";

const FRESH_MS = 4 * 60 * 1000;

type ReadyLink = { status: "ready"; url: string; frameUrl: string; fileName: string; fetchedAt: number };
type Entry = ReadyLink | { status: "error"; message: string };

export type ResumeLink = { status: "loading" } | Entry;

function withEntry(entries: ReadonlyMap<number, Entry>, applicationId: number, entry: Entry | null) {
  const next = new Map(entries);
  if (entry === null) next.delete(applicationId);
  else next.set(applicationId, entry);
  return next;
}

function readyLink(link: ApplicationResume, previous: Entry | undefined): ReadyLink {
  return {
    status: "ready",
    url: link.url,
    frameUrl: previous?.status === "ready" ? previous.frameUrl : link.url,
    fileName: link.file_name,
    fetchedAt: Date.now(),
  };
}

export function useResumeLinks(shownId: number | null) {
  const [entries, setEntries] = useState<ReadonlyMap<number, Entry>>(() => new Map());
  const entry = shownId === null ? undefined : entries.get(shownId);
  const fetchedAt = entry?.status === "ready" ? entry.fetchedAt : null;
  const failed = entry?.status === "error";

  useEffect(() => {
    if (shownId === null || failed) return;
    let active = true;

    function load(applicationId: number) {
      getApplicationResume(applicationId).then(
        (link) => {
          if (active) setEntries((current) => withEntry(current, applicationId, readyLink(link, current.get(applicationId))));
        },
        (error: unknown) => {
          if (!active) return;
          setEntries((current) =>
            current.get(applicationId)?.status === "ready"
              ? current
              : withEntry(current, applicationId, { status: "error", message: getApiErrorMessage(error) }),
          );
        },
      );
    }

    if (fetchedAt === null) {
      load(shownId);
      return () => {
        active = false;
      };
    }
    const timer = window.setTimeout(() => load(shownId), Math.max(fetchedAt + FRESH_MS - Date.now(), 0));
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [shownId, fetchedAt, failed]);

  const select = useCallback((applicationId: number) => {
    const now = Date.now();
    setEntries((current) => {
      const found = current.get(applicationId);
      if (found === undefined) return current;
      if (found.status === "error" || now - found.fetchedAt >= FRESH_MS) return withEntry(current, applicationId, null);
      return withEntry(current, applicationId, { ...found, frameUrl: found.url });
    });
  }, []);

  const link: ResumeLink = entry ?? { status: "loading" };
  return { link, select };
}

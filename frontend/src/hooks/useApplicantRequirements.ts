import { useCallback, useEffect, useState } from "react";
import { getApiErrorMessage } from "@/lib/apiClient";
import { getApplicationRequirements, type ApplicationRequirements } from "@/lib/listingApi";

type Entry = { status: "ready"; data: ApplicationRequirements } | { status: "error"; message: string };

export type Requirements = { status: "loading" } | Entry;

function withEntry(entries: ReadonlyMap<number, Entry>, applicationId: number, entry: Entry | null) {
  const next = new Map(entries);
  if (entry === null) next.delete(applicationId);
  else next.set(applicationId, entry);
  return next;
}

export function useApplicantRequirements(shownId: number | null) {
  const [entries, setEntries] = useState<ReadonlyMap<number, Entry>>(() => new Map());
  const entry = shownId === null ? undefined : entries.get(shownId);
  const known = entry !== undefined;

  useEffect(() => {
    if (shownId === null || known) return;
    let active = true;
    getApplicationRequirements(shownId).then(
      (data) => {
        if (active) setEntries((current) => withEntry(current, shownId, { status: "ready", data }));
      },
      (error: unknown) => {
        if (active) {
          setEntries((current) => withEntry(current, shownId, { status: "error", message: getApiErrorMessage(error) }));
        }
      },
    );
    return () => {
      active = false;
    };
  }, [shownId, known]);

  const select = useCallback((applicationId: number) => {
    setEntries((current) =>
      current.get(applicationId)?.status === "error" ? withEntry(current, applicationId, null) : current,
    );
  }, []);

  const requirements: Requirements = entry ?? { status: "loading" };
  return { requirements, select };
}

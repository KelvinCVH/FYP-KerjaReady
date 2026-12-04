import { useCallback, useEffect, useState } from "react";
import type { ApiDataState } from "@/hooks/useApiData";
import { ApiError, getApiErrorMessage } from "@/lib/apiClient";

type Settled<T> = { key: string; state: ApiDataState<T> };

export function useKeyedApiData<T>(key: string | null, load: () => Promise<T>) {
  const [settled, setSettled] = useState<Settled<T> | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (key === null) return;
    let active = true;
    load().then(
      (data) => {
        if (active) setSettled({ key, state: { status: "ready", data } });
      },
      (error: unknown) => {
        if (!active) return;
        const httpStatus = error instanceof ApiError ? error.status : 0;
        setSettled((current) =>
          current !== null && current.key === key && current.state.status === "ready"
            ? current
            : { key, state: { status: "error", httpStatus, message: getApiErrorMessage(error) } },
        );
      },
    );
    return () => {
      active = false;
    };
  }, [key, load, attempt]);

  const retry = useCallback(() => {
    setSettled(null);
    setAttempt((count) => count + 1);
  }, []);

  const refresh = useCallback(() => setAttempt((count) => count + 1), []);

  const setData = useCallback((update: (data: T) => T) => {
    setSettled((current) =>
      current !== null && current.state.status === "ready"
        ? { key: current.key, state: { status: "ready", data: update(current.state.data) } }
        : current,
    );
  }, []);

  const state: ApiDataState<T> =
    key !== null && settled !== null && settled.key === key ? settled.state : { status: "loading" };
  const latest = settled !== null && settled.state.status === "ready" ? settled.state.data : null;

  return { state, retry, refresh, setData, latest };
}

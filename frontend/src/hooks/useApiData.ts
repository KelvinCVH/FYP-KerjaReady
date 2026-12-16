import { useCallback, useEffect, useState } from "react";
import { ApiError, getApiErrorMessage } from "@/lib/apiClient";

export type ApiDataState<T> =
  | { status: "loading" }
  | { status: "error"; httpStatus: number; message: string }
  | { status: "ready"; data: T };

export function useApiData<T>(load: () => Promise<T>) {
  const [state, setState] = useState<ApiDataState<T>>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    load().then(
      (data) => {
        if (active) setState({ status: "ready", data });
      },
      (error: unknown) => {
        if (!active) return;
        const httpStatus = error instanceof ApiError ? error.status : 0;
        setState((current) =>
          current.status === "ready" ? current : { status: "error", httpStatus, message: getApiErrorMessage(error) },
        );
      },
    );
    return () => {
      active = false;
    };
  }, [load, attempt]);

  const retry = useCallback(() => {
    setState({ status: "loading" });
    setAttempt((count) => count + 1);
  }, []);

  const refresh = useCallback(() => setAttempt((count) => count + 1), []);

  const setData = useCallback((update: (data: T) => T) => {
    setState((current) => (current.status === "ready" ? { status: "ready", data: update(current.data) } : current));
  }, []);

  return { state, retry, refresh, setData };
}

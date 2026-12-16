import type { ApiDataState } from "@/hooks/useApiData";

export type Loaded<T> = { state: ApiDataState<T>; retry: () => void };

export function dataOf<T>({ state }: Loaded<T>) {
  return state.status === "ready" ? state.data : undefined;
}

export function retryFailed(inputs: Loaded<unknown>[]) {
  for (const { state, retry } of inputs) if (state.status === "error") retry();
}

export function loadingAnnouncement(inputs: Loaded<unknown>[]) {
  if (inputs.some(({ state }) => state.status === "loading")) return "Loading your dashboard…";
  if (inputs.some(({ state }) => state.status === "error")) return "Some of your dashboard couldn’t load.";
  return "";
}

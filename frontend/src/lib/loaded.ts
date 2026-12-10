import type { ApiDataState } from "@/hooks/useApiData";

// One route's answer with its Try Again, shared by every dashboard section that uses the route
export type Loaded<T> = { state: ApiDataState<T>; retry: () => void };

// The data once it is in, otherwise undefined (null is a real answer, such as no resume)
export function dataOf<T>({ state }: Loaded<T>) {
  return state.status === "ready" ? state.data : undefined;
}

// Try Again: only the routes that failed
export function retryFailed(inputs: Loaded<unknown>[]) {
  for (const { state, retry } of inputs) if (state.status === "error") retry();
}

// What a screen reader hears as a dashboard loads, and once if any part of it fails
export function loadingAnnouncement(inputs: Loaded<unknown>[]) {
  if (inputs.some(({ state }) => state.status === "loading")) return "Loading your dashboard…";
  if (inputs.some(({ state }) => state.status === "error")) return "Some of your dashboard couldn’t load.";
  return "";
}

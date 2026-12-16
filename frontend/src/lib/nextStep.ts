import type { ApiDataState } from "@/hooks/useApiData";

export type NextStep = { rule: number; title: string; line: string; button: string; to: string };

export type NextStepState<T extends NextStep = NextStep> =
  | { status: "loading" }
  | { status: "error"; httpStatus: number; message: string }
  | { status: "ready"; next: T };

export function notReady(state: Exclude<ApiDataState<unknown>, { status: "ready" }>): NextStepState<never> {
  return state;
}

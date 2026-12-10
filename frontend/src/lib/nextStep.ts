import type { ApiDataState } from "@/hooks/useApiData";

// The Next Step panel on the dashboards (KR-240). rule is the number of the rule that applied.
export type NextStep = { rule: number; title: string; line: string; button: string; to: string };

export type NextStepState<T extends NextStep = NextStep> =
  | { status: "loading" }
  | { status: "error"; httpStatus: number; message: string }
  | { status: "ready"; next: T };

// Rules are checked in order, so one whose data is still loading or has failed can't be skipped: a later rule might
// then be shown wrongly. The panel waits, or offers Try Again, instead.
export function notReady(state: Exclude<ApiDataState<unknown>, { status: "ready" }>): NextStepState<never> {
  return state;
}

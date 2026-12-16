export type ChartTone = "done" | "pending" | "declined";

export const CHART_TONE: Record<ChartTone, string> = {
  done: "bg-chart-done",
  pending: "bg-chart-pending",
  declined: "bg-chart-declined",
};

export type ChartPart = { label: string; value: number; tone: ChartTone };

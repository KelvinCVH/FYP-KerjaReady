// Chart colours by meaning (DESIGN.md 5.4)
export type ChartTone = "done" | "pending" | "declined";

export const CHART_TONE: Record<ChartTone, string> = {
  done: "bg-chart-done",
  pending: "bg-chart-pending",
  declined: "bg-chart-declined",
};

// One part of a stacked bar, and its line in the legend
export type ChartPart = { label: string; value: number; tone: ChartTone };

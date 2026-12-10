import { cn } from "cn";

type SegmentedMeterProps = {
  // What the meter says, for screen readers and the tooltip
  label: string;
  filled: number;
  total: number;
};

export default function SegmentedMeter({ label, filled, total }: SegmentedMeterProps) {
  return (
    <div role="img" aria-label={label} title={label} className="flex h-2 gap-0.5">
      {Array.from({ length: total }, (_, index) => (
        <span key={index} className={cn("flex-1 rounded-sm", index < filled ? "bg-chart-done" : "bg-chart-track")} />
      ))}
    </div>
  );
}

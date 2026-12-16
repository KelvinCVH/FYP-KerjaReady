import { cn } from "cn";
import { CHART_TONE, type ChartPart } from "./chartTones";

type SplitBarProps = {
  label: string;
  parts: ChartPart[];
  width?: number;
  className?: string;
};

export default function SplitBar({ label, parts, width, className }: SplitBarProps) {
  const shown = parts.filter((part) => part.value > 0);
  const onBaseline = width !== undefined;

  return (
    <div
      role="img"
      aria-label={label}
      className={cn("flex h-2 gap-0.5", className)}
      style={onBaseline ? { width: `${width}%` } : undefined}
    >
      {shown.map((part, index) => (
        <span
          key={part.label}
          title={`${part.label}: ${part.value}`}
          className={cn(
            "min-w-1 basis-0",
            CHART_TONE[part.tone],
            !onBaseline && "rounded-sm",
            onBaseline && index === shown.length - 1 && "rounded-r-sm",
          )}
          style={{ flexGrow: part.value }}
        />
      ))}
    </div>
  );
}

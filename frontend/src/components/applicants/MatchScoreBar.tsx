import { cn } from "cn";

export default function MatchScoreBar({ percent, className }: { percent: number; className?: string }) {
  return (
    <div aria-hidden="true" className={cn("h-1.5 overflow-hidden rounded-md bg-muted", className)}>
      <div
        className="h-full origin-left rounded-md bg-primary"
        style={{ transform: `scaleX(${Math.min(Math.max(percent, 0), 100) / 100})` }}
      />
    </div>
  );
}

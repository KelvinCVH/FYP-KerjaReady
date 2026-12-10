import { cn } from "cn";
import NextStepPanel from "@/components/dashboard/NextStepPanel";
import StepMarker from "@/components/roadmap/StepMarker";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { CandidateProgress, ProgressStep, StepDetail } from "@/lib/candidateProgress";

type ProgressCardProps = {
  progress: CandidateProgress;
  // Try Again: reloads only the routes that failed
  onRetry: () => void;
};

// What the marker's colour says, for screen readers. A step still loading or failed says so in its detail line.
const STATUS_TEXT: Partial<Record<ProgressStep["status"], string>> = { done: "Done", next: "Next", todo: "Not done" };

function Detail({ detail }: { detail: StepDetail }) {
  if (detail.status === "loading") return <Skeleton aria-hidden="true" className="mt-1 h-4 w-28" />;
  return (
    <p className="text-sm text-muted-foreground wrap-anywhere tabular-nums">
      {detail.status === "error" ? "Couldn’t load" : detail.text}
    </p>
  );
}

function Step({ step, isLast }: { step: ProgressStep; isLast: boolean }) {
  const statusText = STATUS_TEXT[step.status];

  return (
    <li aria-current={step.status === "next" ? "step" : undefined} className="min-w-0">
      <div className="flex items-center gap-2 pr-2">
        <StepMarker step={step.number} done={step.status === "done"} next={step.status === "next"} />
        {!isLast && (
          <span
            aria-hidden="true"
            className={cn("h-0.5 flex-1", step.status === "done" ? "bg-primary" : "bg-border")}
          />
        )}
      </div>
      <div className="mt-3 pr-3">
        <p className="text-sm font-semibold">
          {step.title}
          {statusText && <span className="sr-only">: {statusText}</span>}
        </p>
        <Detail detail={step.detail} />
      </div>
    </li>
  );
}

export default function ProgressCard({ progress, onRetry }: ProgressCardProps) {
  const { next, steps, done } = progress;

  return (
    <section aria-labelledby="your-progress-heading" className="overflow-hidden rounded-xl border bg-card">
      <div className="p-6">
        <div className="flex min-h-6 items-center justify-between gap-4">
          <h2 id="your-progress-heading" className="text-base font-semibold">
            Your Progress
          </h2>
          {done.status === "loading" && <Skeleton aria-hidden="true" className="h-5 w-32" />}
          {done.status === "ready" && (
            <p className="text-sm text-muted-foreground tabular-nums">
              {done.count} of {steps.length} steps done
            </p>
          )}
          {done.status === "error" && (
            <div className="-my-2.5 flex min-h-11 items-center gap-1">
              <p className="text-sm text-muted-foreground">Some steps couldn’t load</p>
              {/* The Next Step panel has its own Try Again when it needs one */}
              {next.status !== "error" && (
                <Button
                  type="button"
                  variant="ghost"
                  className="px-2 text-primary hover:text-primary-hover focus-visible:ring-offset-card"
                  onClick={onRetry}
                >
                  <span>
                    Try Again<span className="sr-only">: your progress</span>
                  </span>
                </Button>
              )}
            </div>
          )}
        </div>
        <ol className="mt-5 grid grid-cols-5">
          {steps.map((step) => (
            <Step key={step.number} step={step} isLast={step.number === steps.length} />
          ))}
        </ol>
      </div>
      <NextStepPanel state={next} onRetry={onRetry} heading="h3" className="border-t" />
    </section>
  );
}

import { Link } from "react-router";
import { Compass } from "lucide-react";
import { cn } from "cn";
import { sectionIconTile } from "@/components/profile/styles";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { NextStepState } from "@/lib/nextStep";

type NextStepPanelProps = {
  state: NextStepState;
  onRetry: () => void;
  // h3 inside the Your Progress card, h2 on its own
  heading: "h2" | "h3";
  className?: string;
};

// What to do next. It waits, or offers Try Again, when the data for a rule isn't in (lib/nextStep.ts).
export default function NextStepPanel({ state, onRetry, heading: Heading, className }: NextStepPanelProps) {
  function renderText() {
    if (state.status === "loading") {
      return (
        <div aria-hidden="true">
          <Skeleton className="mt-1 h-5 w-64 bg-emerald-100" />
          <Skeleton className="mt-2 h-4 w-96 bg-emerald-100" />
        </div>
      );
    }
    if (state.status === "error") {
      return (
        <div>
          <Heading className="text-base font-semibold">Couldn’t Load Your Next Step</Heading>
          <p className="text-sm text-muted-foreground">
            {state.httpStatus === 503 ? state.message : "Check your connection, then try again."}
          </p>
        </div>
      );
    }
    return (
      <>
        <Heading className="text-base font-semibold wrap-anywhere">{state.next.title}</Heading>
        <p className="text-sm text-muted-foreground wrap-anywhere tabular-nums">{state.next.line}</p>
      </>
    );
  }

  return (
    <div className={cn("flex min-h-24 items-center gap-4 bg-primary-subtle px-6 py-4", className)}>
      <div className={cn(sectionIconTile, "bg-card text-primary")}>
        <Compass aria-hidden="true" />
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium text-primary">Next Step</p>
        {renderText()}
      </div>
      {state.status === "ready" && (
        <Button asChild className="focus-visible:ring-offset-primary-subtle">
          <Link to={state.next.to}>{state.next.button}</Link>
        </Button>
      )}
      {state.status === "error" && (
        <Button type="button" variant="outline" className="focus-visible:ring-offset-primary-subtle" onClick={onRetry}>
          Try Again<span className="sr-only">: your next step</span>
        </Button>
      )}
    </div>
  );
}

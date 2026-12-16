import { Check, Circle } from "lucide-react";
import { cn } from "cn";

type StepMarkerProps = {
  step?: number;
  done?: boolean;
  next?: boolean;
};

export default function StepMarker({ step, done = false, next = false }: StepMarkerProps) {
  return (
    <span aria-hidden="true" className="relative grid size-7 place-items-center">
      <Circle
        className={cn(
          "col-start-1 row-start-1 size-7",
          done ? "fill-primary text-primary" : "fill-card",
          !done && (next ? "text-primary" : "text-input"),
        )}
      />
      {done ? (
        <Check className="col-start-1 row-start-1 size-4 text-primary-foreground" />
      ) : (
        step !== undefined && (
          <span
            className={cn("col-start-1 row-start-1 text-xs font-semibold tabular-nums", next && "text-primary")}
          >
            {step}
          </span>
        )
      )}
    </span>
  );
}

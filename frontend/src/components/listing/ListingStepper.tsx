import { Circle, CircleCheck, CircleDot } from "lucide-react";
import { cn } from "cn";

export type ListingStep = "details" | "skills";

const STEPS: { key: ListingStep; label: string }[] = [
  { key: "details", label: "Job Details" },
  { key: "skills", label: "Required Skills" },
];

export default function ListingStepper({ step }: { step: ListingStep }) {
  const currentIndex = STEPS.findIndex((item) => item.key === step);

  return (
    <nav aria-label="Listing steps">
      <ol className="flex flex-wrap items-center gap-x-3 gap-y-2">
        {STEPS.map((item, index) => {
          const done = index < currentIndex;
          const current = index === currentIndex;
          const Icon = done ? CircleCheck : current ? CircleDot : Circle;
          return (
            <li key={item.key} aria-current={current ? "step" : undefined} className="flex items-center gap-3">
              {index > 0 && <span aria-hidden="true" className="hidden h-px w-8 bg-border sm:block" />}
              <span
                className={cn(
                  "flex items-center gap-2 text-sm",
                  done || current ? "font-medium text-foreground" : "text-muted-foreground",
                )}
              >
                <Icon aria-hidden="true" className={cn("size-5", done || current ? "text-primary" : "text-muted-foreground")} />
                {item.label}
                {done && <span className="sr-only">(done)</span>}
              </span>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

import type { ReactNode } from "react";
import { Link } from "react-router";
import { ArrowRight, Circle, CircleCheck } from "lucide-react";
import { Button } from "@/components/ui/button";

// Something a section needs before it can show: a link to its page until it is there
export type Need = { label: string; met: boolean; to: string };

type EmptyPanelProps = {
  title: string;
  children: ReactNode;
  needs?: Need[];
  action?: ReactNode;
};

export default function EmptyPanel({ title, children, needs, action }: EmptyPanelProps) {
  return (
    <div className="flex flex-1 flex-col justify-center rounded-xl bg-background p-5">
      <h3 className="text-base font-medium">{title}</h3>
      <p className="mt-0.5 max-w-[65ch] text-sm leading-relaxed text-muted-foreground">{children}</p>
      {needs && needs.length > 0 && (
        <>
          <p className="mt-4 text-sm font-medium text-muted-foreground">Needs First</p>
          <ul className="mt-2 flex flex-wrap gap-2">
            {needs.map(({ label, met, to }) => (
              <li key={label}>
                {met ? (
                  <span className="inline-flex h-11 items-center gap-2 rounded-lg bg-emerald-50 px-3.5 text-sm font-medium text-emerald-800">
                    <CircleCheck aria-hidden="true" className="size-4 shrink-0" />
                    {label}
                    <span className="sr-only"> (done)</span>
                  </span>
                ) : (
                  <Button asChild variant="outline" className="px-3.5">
                    <Link to={to}>
                      <Circle aria-hidden="true" className="size-4 text-muted-foreground" />
                      {label}
                      <ArrowRight aria-hidden="true" className="size-4" />
                    </Link>
                  </Button>
                )}
              </li>
            ))}
          </ul>
        </>
      )}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

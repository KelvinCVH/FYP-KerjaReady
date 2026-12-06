import { useEffect, useId, useRef } from "react";
import { cn } from "cn";
import { CircleAlert, CircleCheck, CircleDashed, RefreshCw } from "lucide-react";
import EvidenceRow from "@/components/applicants/EvidenceRow";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { Requirements } from "@/hooks/useApplicantRequirements";
import { scrollBehaviour } from "@/hooks/useSnapCarousel";
import type { InsightSkill } from "@/lib/insightText";
import type { ApplicationRequirements } from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";

type ApplicantRequirementsProps = {
  requirements: Requirements;
  highlight: InsightSkill | null;
  onRetry: () => void;
};

function isSkill(name: string, highlight: InsightSkill | null) {
  return highlight !== null && name.toLocaleLowerCase("en-MY") === highlight.name.toLocaleLowerCase("en-MY");
}

function GroupHeading({ id, evidenced, count }: { id: string; evidenced: boolean; count: number }) {
  const Icon = evidenced ? CircleCheck : CircleDashed;

  return (
    <h4
      id={id}
      className={`flex items-center gap-2 text-sm font-semibold ${evidenced ? "text-emerald-800" : "text-zinc-700"}`}
    >
      <Icon aria-hidden="true" className="size-4 shrink-0" />
      <span>
        {evidenced ? "Evidenced in Resume" : "Not Evidenced in Resume"}{" "}
        <span className="tabular-nums">({formatCount(count)})</span>
      </span>
    </h4>
  );
}

function SkillGroups({ data, highlight }: { data: ApplicationRequirements; highlight: InsightSkill | null }) {
  const evidencedId = useId();
  const notEvidencedId = useId();
  const { evidenced, not_evidenced: notEvidenced } = data;

  if (evidenced.length === 0 && notEvidenced.length === 0) {
    return <p className="mt-3 text-sm text-muted-foreground">This listing has no required skills.</p>;
  }

  return (
    <div className="mt-4 space-y-5">
      {evidenced.length > 0 && (
        <div>
          <GroupHeading id={evidencedId} evidenced count={evidenced.length} />
          <p className="mt-1 text-sm text-muted-foreground">Open a skill to see the resume line that evidences it.</p>
          <ul aria-labelledby={evidencedId} className="mt-2 space-y-0.5">
            {evidenced.map((skill) => (
              <EvidenceRow key={skill.name} skill={skill} highlighted={isSkill(skill.name, highlight)} />
            ))}
          </ul>
        </div>
      )}
      {notEvidenced.length > 0 && (
        <div>
          <GroupHeading id={notEvidencedId} evidenced={false} count={notEvidenced.length} />
          <ul aria-labelledby={notEvidencedId} className="mt-3 flex flex-wrap gap-2">
            {notEvidenced.map((skill) => {
              const highlighted = isSkill(skill.name, highlight);
              return (
                <li
                  key={skill.name}
                  translate="no"
                  tabIndex={highlighted ? -1 : undefined}
                  data-highlighted={highlighted || undefined}
                  className={cn(
                    "max-w-full rounded-lg bg-zinc-100 px-2.5 py-1 text-sm wrap-anywhere text-zinc-700",
                    highlighted && "bg-primary-subtle text-zinc-900 outline-none ring-2 ring-primary",
                  )}
                >
                  {skill.name}
                </li>
              );
            })}
          </ul>
          <p className="mt-3 text-sm text-muted-foreground">
            These weren’t found in the resume. The candidate may still have them.
          </p>
        </div>
      )}
    </div>
  );
}

export default function ApplicantRequirements({ requirements, highlight, onRetry }: ApplicantRequirementsProps) {
  const headingId = useId();
  const sectionRef = useRef<HTMLElement>(null);
  const ready = requirements.status === "ready";

  useEffect(() => {
    if (!ready || highlight === null) return;
    const frame = requestAnimationFrame(() => {
      const target = sectionRef.current?.querySelector<HTMLElement>("[data-highlighted]");
      if (!target) return;
      target.scrollIntoView({ block: "center", behavior: scrollBehaviour() });
      target.focus({ preventScroll: true });
    });
    return () => cancelAnimationFrame(frame);
  }, [ready, highlight]);

  return (
    <section ref={sectionRef} aria-labelledby={headingId}>
      <h3 id={headingId} className="text-base font-semibold text-balance">
        Required Skills
      </h3>
      {requirements.status === "loading" && (
        <>
          <p role="status" className="sr-only">
            Loading required skills…
          </p>
          <div aria-hidden="true" className="mt-4 space-y-4">
            <Skeleton className="h-5 w-48" />
            {[0, 1, 2, 3, 4].map((row) => (
              <Skeleton key={row} className="ml-2 h-5 w-40" />
            ))}
          </div>
        </>
      )}
      {requirements.status === "error" && (
        <div className="mt-4 rounded-xl border p-4">
          <p role="alert" className="flex gap-2 text-sm">
            <CircleAlert aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-red-700" />
            We couldn’t load the required skills. The match score above is still correct.
          </p>
          <Button type="button" variant="outline" className="mt-3" onClick={onRetry}>
            <RefreshCw aria-hidden="true" />
            Try Again
          </Button>
        </div>
      )}
      {requirements.status === "ready" && <SkillGroups data={requirements.data} highlight={highlight} />}
    </section>
  );
}

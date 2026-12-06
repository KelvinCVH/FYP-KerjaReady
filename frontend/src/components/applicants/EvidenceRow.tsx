import { cn } from "cn";
import { ChevronRight } from "lucide-react";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import type { EvidencedRequirement } from "@/lib/listingApi";
import { MATCH_NOTES } from "@/lib/matchNotes";

type EvidenceRowProps = {
  skill: EvidencedRequirement;
  highlighted?: boolean;
};

export default function EvidenceRow({ skill, highlighted = false }: EvidenceRowProps) {
  const note = MATCH_NOTES[skill.match_method] ?? null;

  return (
    <Collapsible asChild defaultOpen={highlighted}>
      <li>
        <CollapsibleTrigger
          data-highlighted={highlighted || undefined}
          className={cn(
            "group flex min-h-11 w-full items-center gap-2 rounded-lg px-2 py-2 text-left text-sm outline-none transition-colors duration-150 hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card",
            highlighted && "bg-primary-subtle ring-1 ring-primary hover:bg-primary-subtle",
          )}
        >
          <ChevronRight
            aria-hidden="true"
            className="size-4 shrink-0 text-muted-foreground transition-transform duration-150 group-data-[state=open]:rotate-90"
          />
          <span translate="no" className="min-w-0 flex-1 wrap-anywhere">
            {skill.name}
          </span>
        </CollapsibleTrigger>
        <CollapsibleContent className="pt-1 pb-2 pl-8">
          <p className="rounded-lg bg-muted px-3 py-2.5 text-sm break-words">“{skill.evidence}”</p>
          {note && <p className="mt-1.5 text-sm text-muted-foreground">{note}</p>}
        </CollapsibleContent>
      </li>
    </Collapsible>
  );
}

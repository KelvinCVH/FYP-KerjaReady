import { ListChecks } from "lucide-react";
import LoadingButton from "@/components/LoadingButton";

type MatchScoresStripProps = {
  fileName: string;
  pending: boolean;
  onShow: () => void;
};

export default function MatchScoresStrip({ fileName, pending, onShow }: MatchScoresStripProps) {
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-3 rounded-xl border bg-card px-5 py-4">
      <span
        aria-hidden="true"
        className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-primary-subtle text-primary"
      >
        <ListChecks className="size-5" />
      </span>
      <div className="min-w-0 flex-1">
        <p className="text-base font-semibold text-balance">See How Well You Match These Jobs</p>
        <p className="mt-0.5 text-sm break-words text-muted-foreground">
          Compare each job’s required skills with your latest resume, <span translate="no">{fileName}</span>.
        </p>
      </div>
      <LoadingButton type="button" pending={pending} pendingLabel="Matching…" onClick={onShow}>
        <span className="inline-flex items-center gap-2">
          <ListChecks aria-hidden="true" />
          Show Match Scores
        </span>
      </LoadingButton>
    </div>
  );
}

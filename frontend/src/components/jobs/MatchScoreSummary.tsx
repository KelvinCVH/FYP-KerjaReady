import { Info } from "lucide-react";
import { formatDate } from "@/lib/formatDate";
import type { AssessedResume, MatchScore } from "@/lib/listingApi";
import { formatCount, formatPercent } from "@/lib/listingDetails";

type MatchScoreSummaryProps = {
  match: MatchScore;
  resume: AssessedResume;
};

export default function MatchScoreSummary({ match, resume }: MatchScoreSummaryProps) {
  const { percent, evidenced_count: evidenced, required_count: required } = match;

  return (
    <div className="mt-5">
      <h3 className="text-base font-semibold text-balance">Match Score</h3>
      <div className="mt-2 flex items-center gap-4">
        <p className="font-mono text-4xl font-semibold tabular-nums">{formatPercent(percent)}</p>
        <div className="min-w-0 flex-1">
          <p className="text-base tabular-nums">
            {formatCount(evidenced)} of {formatCount(required)} required {required === 1 ? "skill" : "skills"}{" "}
            {evidenced === 1 ? "is" : "are"} evidenced in your resume
          </p>
          <div aria-hidden="true" className="mt-2 h-1.5 overflow-hidden rounded-md bg-muted">
            <div
              className="h-full origin-left rounded-md bg-primary"
              style={{ transform: `scaleX(${Math.min(Math.max(percent, 0), 100) / 100})` }}
            />
          </div>
        </div>
      </div>
      <p className="mt-3 flex gap-2 text-sm text-muted-foreground">
        <Info aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
        <span className="min-w-0 break-words">
          Based on automated matching of your latest resume, <span translate="no">{resume.file_name}</span>, assessed
          on{" "}
          <time dateTime={resume.assessed_at} className="tabular-nums">
            {formatDate(resume.assessed_at)}
          </time>
          . It shows which required skills your resume evidences, not your ability.
        </span>
      </p>
    </div>
  );
}

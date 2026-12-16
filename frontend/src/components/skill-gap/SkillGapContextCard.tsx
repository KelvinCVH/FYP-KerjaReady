import { useId } from "react";
import { Target } from "lucide-react";
import ChangeOnProfileLink from "@/components/profile/ChangeOnProfileLink";
import { profileCard, sectionIconTile } from "@/components/profile/styles";
import { Skeleton } from "@/components/ui/skeleton";
import { formatMonth } from "@/lib/formatDate";
import type { ResumeSummary } from "@/lib/resumeApi";
import type { SkillGapRole } from "@/lib/skillGapApi";
import ResumeSelect from "./ResumeSelect";

export type SkillCounts = { evidenced: number; total: number } | "loading" | null;

type SkillGapContextCardProps = {
  targetRole: SkillGapRole;
  counts: SkillCounts;
  resumes: ResumeSummary[];
  selectedId: number;
  onSelect: (resumeId: number) => void;
};

function PostedRange({ first, last }: { first?: string | null; last?: string | null }) {
  if (!first || !last) return null;
  const from = formatMonth(first);
  const to = formatMonth(last);
  const separator = <span aria-hidden="true"> · </span>;
  if (from === to) {
    return (
      <>
        Posted{" "}
        <time dateTime={last} className="whitespace-nowrap">
          {to}
        </time>
        {separator}
      </>
    );
  }
  return (
    <>
      Posted{" "}
      <time dateTime={first} className="whitespace-nowrap">
        {from}
      </time>{" "}
      to{" "}
      <time dateTime={last} className="whitespace-nowrap">
        {to}
      </time>
      {separator}
    </>
  );
}

export default function SkillGapContextCard({
  targetRole,
  counts,
  resumes,
  selectedId,
  onSelect,
}: SkillGapContextCardProps) {
  const resumeLabelId = useId();
  const postings = targetRole.posting_count;
  const showCounts = counts === "loading" || (counts !== null && counts.total > 0);

  return (
    <div
      className={`${profileCard} grid gap-x-10 gap-y-5 py-5 sm:grid-cols-[minmax(0,1fr)_auto] lg:grid-cols-[minmax(0,1fr)_auto_minmax(0,22rem)] lg:items-center`}
    >
      <div className="flex min-w-0 items-center gap-4">
        <div className={`${sectionIconTile} bg-primary-subtle text-primary`}>
          <Target aria-hidden="true" />
        </div>
        <div className="min-w-0">
          <p className="text-sm text-muted-foreground">Target role</p>
          <p className="text-lg font-semibold break-words">{targetRole.title}</p>
          <p className="text-sm text-muted-foreground">
            <span className="tabular-nums">{postings}</span> entry-level job{" "}
            {postings === 1 ? "posting" : "postings"} in Malaysia
          </p>
          <p className="text-sm text-muted-foreground">
            <PostedRange first={targetRole.first_posted} last={targetRole.last_posted} />
            <ChangeOnProfileLink />
          </p>
        </div>
      </div>

      <div>
        {showCounts && (
          <>
            <p className="text-sm text-muted-foreground">Skills evidenced</p>
            {counts === "loading" ? (
              <Skeleton aria-hidden="true" className="mt-1 h-8 w-20" />
            ) : (
              <p className="text-2xl font-semibold tabular-nums">
                {counts?.evidenced} of {counts?.total}
              </p>
            )}
          </>
        )}
      </div>

      <div className="min-w-0 sm:col-span-2 lg:col-span-1">
        <p id={resumeLabelId} className="mb-1.5 text-sm text-muted-foreground">
          Resume
        </p>
        <ResumeSelect resumes={resumes} value={selectedId} onChange={onSelect} labelId={resumeLabelId} />
      </div>
    </div>
  );
}

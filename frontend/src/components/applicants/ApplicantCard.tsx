import type { Ref } from "react";
import { ClipboardCheck, Eye, FileText, Mail } from "lucide-react";
import ApplicantAvatar from "@/components/applicants/ApplicantAvatar";
import ApplicantInsight from "@/components/applicants/ApplicantInsight";
import DecisionBanner from "@/components/applicants/DecisionBanner";
import MatchScoreBar from "@/components/applicants/MatchScoreBar";
import { emailLink } from "@/components/applicants/styles";
import { Button } from "@/components/ui/button";
import { formatDate } from "@/lib/formatDate";
import type { InsightSkill } from "@/lib/insightText";
import type { Applicant, ApplicantInsight as Insight } from "@/lib/listingApi";
import { evidencedText, formatPercent } from "@/lib/listingDetails";

type ApplicantCardProps = {
  applicant: Applicant;
  insight: Insight;
  insightPending: boolean;
  insightError: string | null;
  viewButtonRef: Ref<HTMLButtonElement>;
  onOpen: (button: HTMLButtonElement) => void;
  onStartInsight: () => Promise<boolean>;
  onSelectSkill: (skill: InsightSkill, button: HTMLButtonElement) => void;
};

export default function ApplicantCard({
  applicant,
  insight,
  insightPending,
  insightError,
  viewButtonRef,
  onOpen,
  onStartInsight,
  onSelectSkill,
}: ApplicantCardProps) {
  const { candidate_name: name, candidate_email: email, applied_at, status, decided_at, match } = applicant;

  return (
    <li className="flex min-h-75 min-w-0 flex-col rounded-xl border bg-card p-5">
      <div className="flex gap-3">
        <ApplicantAvatar name={name} />
        <div className="min-w-0 flex-1 leading-5">
          <h3 translate="no" title={name} className="truncate text-base leading-5 font-semibold">
            {name}
          </h3>
          <a href={`mailto:${email}`} translate="no" title={email} className={`${emailLink} align-top`}>
            <Mail aria-hidden="true" className="size-4 shrink-0" />
            <span className="truncate">{email}</span>
          </a>
          <p className="text-sm text-muted-foreground tabular-nums">
            Applied <time dateTime={applied_at}>{formatDate(applied_at)}</time>
          </p>
        </div>
      </div>

      <div className="mt-3 flex items-center gap-3 rounded-lg border pl-3">
        <FileText aria-hidden="true" className="size-4 shrink-0 text-primary" />
        <span className="sr-only">Resume: </span>
        <span translate="no" title={applicant.resume_file_name} className="min-w-0 flex-1 truncate text-sm">
          {applicant.resume_file_name}
        </span>
        <Button
          ref={viewButtonRef}
          type="button"
          variant="ghost"
          aria-haspopup="dialog"
          className="px-3 text-primary hover:text-primary-hover focus-visible:ring-offset-card"
          onClick={(event) => onOpen(event.currentTarget)}
        >
          <Eye aria-hidden="true" className="size-4" />
          <span>
            View<span className="sr-only"> resume from {name}</span>
          </span>
        </Button>
      </div>

      <div className="mt-4">
        <p className="flex items-baseline justify-between gap-3 text-sm">
          <span className="text-zinc-700">Match Score</span>
          <span className="font-mono text-base leading-5 font-semibold tabular-nums">{formatPercent(match.percent)}</span>
        </p>
        <MatchScoreBar percent={match.percent} className="mt-2" />
        <p className="mt-2 text-sm text-muted-foreground tabular-nums">{evidencedText(match)}</p>
      </div>

      <ApplicantInsight
        name={name}
        insight={insight}
        skillsMatchedAt={applicant.skills_matched_at}
        pending={insightPending}
        error={insightError}
        onStart={onStartInsight}
        onSelectSkill={onSelectSkill}
      />

      <div className="mt-auto pt-4">
        {status === "submitted" ? (
          <Button
            type="button"
            variant="outline"
            aria-haspopup="dialog"
            aria-label={`Review and Decide, ${name}`}
            className="w-full"
            onClick={(event) => onOpen(event.currentTarget)}
          >
            <ClipboardCheck aria-hidden="true" />
            Review and Decide
          </Button>
        ) : (
          <DecisionBanner status={status} decidedAt={decided_at} />
        )}
      </div>
    </li>
  );
}

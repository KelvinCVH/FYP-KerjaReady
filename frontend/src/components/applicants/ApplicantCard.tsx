import type { Ref } from "react";
import { CircleCheck, CircleX, Eye, FileText, Mail } from "lucide-react";
import ApplicantAvatar from "@/components/applicants/ApplicantAvatar";
import DecisionBanner from "@/components/applicants/DecisionBanner";
import MatchScoreBar from "@/components/applicants/MatchScoreBar";
import { emailLink } from "@/components/applicants/styles";
import { Button } from "@/components/ui/button";
import { formatDate } from "@/lib/formatDate";
import type { Applicant } from "@/lib/listingApi";
import { formatCount, formatPercent } from "@/lib/listingDetails";

export type ViewerMode = "summary" | "accept" | "reject";

type ApplicantCardProps = {
  applicant: Applicant;
  position: number;
  viewButtonRef: Ref<HTMLButtonElement>;
  onOpen: (mode: ViewerMode, button: HTMLButtonElement) => void;
};

export default function ApplicantCard({ applicant, position, viewButtonRef, onOpen }: ApplicantCardProps) {
  const { candidate_name: name, candidate_email: email, applied_at, status, decided_at, match } = applicant;

  return (
    <li className="flex h-70 min-w-0 flex-col rounded-xl border bg-card p-5">
      <div className="flex gap-3">
        <ApplicantAvatar name={name} />
        <div className="min-w-0 flex-1">
          <h3 translate="no" title={name} className="truncate text-base font-semibold">
            {name}
          </h3>
          <a href={`mailto:${email}`} translate="no" title={email} className={emailLink}>
            <Mail aria-hidden="true" className="size-4 shrink-0" />
            <span className="truncate">{email}</span>
          </a>
          <p className="text-sm text-muted-foreground tabular-nums">
            Applied <time dateTime={applied_at}>{formatDate(applied_at)}</time>
            <span aria-hidden="true"> · </span>
            <span className="sr-only">, applicant </span>#{formatCount(position)}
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
          onClick={(event) => onOpen("summary", event.currentTarget)}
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
          <span className="font-mono text-base font-semibold tabular-nums">{formatPercent(match.percent)}</span>
        </p>
        <MatchScoreBar percent={match.percent} className="mt-2" />
      </div>

      <div className="mt-auto pt-4">
        {status === "submitted" ? (
          <div className="grid grid-cols-2 gap-2">
            <Button
              type="button"
              variant="outline"
              aria-haspopup="dialog"
              className="text-primary hover:text-primary-hover"
              onClick={(event) => onOpen("accept", event.currentTarget)}
            >
              <CircleCheck aria-hidden="true" />
              <span>
                Accept<span className="sr-only"> {name}</span>
              </span>
            </Button>
            <Button
              type="button"
              variant="outline"
              aria-haspopup="dialog"
              onClick={(event) => onOpen("reject", event.currentTarget)}
            >
              <CircleX aria-hidden="true" />
              <span>
                Reject<span className="sr-only"> {name}</span>
              </span>
            </Button>
          </div>
        ) : (
          <DecisionBanner status={status} decidedAt={decided_at} />
        )}
      </div>
    </li>
  );
}

import { Link } from "react-router";
import { ArrowRight, FileText, MessageCircle } from "lucide-react";
import CompanyTile from "@/components/jobs/CompanyTile";
import StatusBadge from "@/components/StatusBadge";
import { Button } from "@/components/ui/button";
import { formatDate } from "@/lib/formatDate";
import type { CandidateApplication } from "@/lib/listingApi";
import { APPLICATION_STATUS, STATUS } from "@/lib/status";

const linkButton = "px-3 text-primary hover:text-primary-hover focus-visible:ring-offset-card";

type DecisionPanelProps = {
  decidedAt: string | null;
  reason: string | null;
};

function DecisionPanel({ decidedAt, reason }: DecisionPanelProps) {
  return (
    <div className="mt-4 rounded-xl bg-background px-4 py-3">
      <div className="flex flex-wrap items-center gap-x-1.5 gap-y-1 text-sm">
        <MessageCircle aria-hidden="true" className="mr-0.5 size-4 shrink-0 text-zinc-700" />
        <h4 className="font-semibold text-balance text-zinc-700">Recruiter’s Reason</h4>
        {decidedAt && (
          <p className="text-muted-foreground tabular-nums">
            <span aria-hidden="true">· </span>
            Decided on <time dateTime={decidedAt}>{formatDate(decidedAt)}</time>
          </p>
        )}
      </div>
      {reason ? (
        <p className="mt-1 max-w-[65ch] text-sm wrap-anywhere whitespace-pre-line text-zinc-700">{reason}</p>
      ) : (
        <p className="mt-1 text-sm text-muted-foreground">The recruiter did not give a reason.</p>
      )}
    </div>
  );
}

export default function ApplicationRow({ application }: { application: CandidateApplication }) {
  const { listing_id, title, company_name, role_title, listing_open, applied_at, status, resume } = application;

  return (
    <li className="flex gap-4 px-6 py-5">
      <CompanyTile company={company_name} />
      <div className="min-w-0 flex-1">
        <div className="flex items-start justify-between gap-6">
          <div className="min-w-0">
            <h3 className="text-base font-semibold text-balance wrap-anywhere">{title}</h3>
            <p className="mt-0.5 text-sm wrap-anywhere text-zinc-700">
              <span translate="no">{company_name}</span>
              <span aria-hidden="true"> · </span>
              <span className="sr-only">, </span>
              {role_title}
            </p>
            <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted-foreground">
              <span className="tabular-nums">
                Applied <time dateTime={applied_at}>{formatDate(applied_at)}</time>
              </span>
              <span className="inline-flex min-w-0 items-center gap-1.5">
                <FileText aria-hidden="true" className="size-4 shrink-0" />
                <span className="sr-only">Resume sent: </span>
                <span translate="no" className="min-w-0 wrap-anywhere">
                  {resume.file_name}
                </span>
              </span>
            </p>
          </div>

          <div className="flex shrink-0 flex-col items-end gap-2">
            <div className="flex flex-wrap justify-end gap-2">
              {!listing_open && <StatusBadge {...STATUS.closed} label="Listing closed" />}
              <StatusBadge {...APPLICATION_STATUS[status]} />
            </div>
            <div className="flex gap-1">
              {listing_open && (
                <Button asChild variant="ghost" className={linkButton}>
                  <Link to={`/candidate/jobs/${listing_id}`}>
                    <span>
                      View Job<span className="sr-only"> {title}</span>
                    </span>
                    <ArrowRight aria-hidden="true" />
                  </Link>
                </Button>
              )}
              <Button asChild variant="ghost" className={linkButton}>
                <Link to={`/candidate/resume/${resume.resume_id}`}>
                  <FileText aria-hidden="true" />
                  <span>
                    View Resume<span className="sr-only"> sent for {title}</span>
                  </span>
                </Link>
              </Button>
            </div>
          </div>
        </div>

        {status !== "submitted" && (
          <DecisionPanel decidedAt={application.decided_at} reason={application.decision_reason} />
        )}
      </div>
    </li>
  );
}

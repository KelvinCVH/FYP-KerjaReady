import { useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight, CircleAlert, CircleCheck, CircleX, ExternalLink, FileText, Mail, XIcon } from "lucide-react";
import ApplicantAvatar from "@/components/applicants/ApplicantAvatar";
import ApplicantRequirements from "@/components/applicants/ApplicantRequirements";
import DecisionBanner from "@/components/applicants/DecisionBanner";
import DecisionForm from "@/components/applicants/DecisionForm";
import MatchScoreBar from "@/components/applicants/MatchScoreBar";
import { emailLink } from "@/components/applicants/styles";
import FormAlert from "@/components/auth/FormAlert";
import { Button } from "@/components/ui/button";
import { Dialog, DialogClose, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import type { Requirements } from "@/hooks/useApplicantRequirements";
import type { ResumeLink } from "@/hooks/useResumeLinks";
import { scrollBehaviour } from "@/hooks/useSnapCarousel";
import { ApiError, getApiErrorMessage } from "@/lib/apiClient";
import { formatDate } from "@/lib/formatDate";
import type { InsightSkill } from "@/lib/insightText";
import {
  decideApplication,
  type Applicant,
  type Decision,
  type DecisionResult,
  type ListingWithApplicants,
} from "@/lib/listingApi";
import { evidencedText, formatCount, formatPercent } from "@/lib/listingDetails";

export type ViewerMode = "summary" | "accept" | "reject";

type FocusTarget = "accept" | "reject" | "banner" | "alert";

type ApplicantViewerProps = {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  listing: ListingWithApplicants;
  index: number;
  sortLabel: string;
  mode: ViewerMode;
  highlight: InsightSkill | null;
  onModeChange: (mode: ViewerMode) => void;
  onNavigate: (applicationId: number) => void;
  link: ResumeLink;
  onRetryLink: () => void;
  requirements: Requirements;
  onRetryRequirements: () => void;
  onDecided: (applicant: Applicant, result: DecisionResult) => void;
  onStale: () => void;
  onCloseAutoFocus: (event: Event) => void;
};

const unavailable = "aria-disabled:pointer-events-none aria-disabled:opacity-50";

function ResumePane({ applicant, link, onRetry }: { applicant: Applicant; link: ResumeLink; onRetry: () => void }) {
  return (
    <div className="flex min-w-0 flex-1 flex-col bg-muted">
      <div className="flex h-14 shrink-0 items-center gap-3 border-b bg-card px-6">
        <FileText aria-hidden="true" className="size-4 shrink-0 text-primary" />
        <p translate="no" title={applicant.resume_file_name} className="min-w-0 flex-1 truncate text-sm">
          {applicant.resume_file_name}
        </p>
        {link.status === "ready" && (
          <a
            href={link.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex shrink-0 items-center gap-1.5 rounded-md text-sm font-medium text-primary outline-none hover:text-primary-hover hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card"
          >
            <ExternalLink aria-hidden="true" className="size-4" />
            Open in New Tab
          </a>
        )}
      </div>
      <div className="min-h-0 flex-1 p-6">
        {link.status === "ready" && (
          <iframe
            key={applicant.application_id}
            src={link.frameUrl}
            title={`Resume from ${applicant.candidate_name} (PDF)`}
            className="size-full rounded-lg border bg-card"
          />
        )}
        {link.status === "loading" && (
          <Skeleton className="size-full rounded-lg bg-card">
            <span role="status" className="sr-only">
              Loading resume…
            </span>
          </Skeleton>
        )}
        {link.status === "error" && (
          <div className="flex size-full flex-col items-center justify-center rounded-lg border bg-card px-6 text-center">
            <p role="alert" className="flex gap-2 text-base font-medium">
              <CircleAlert aria-hidden="true" className="mt-0.5 size-5 shrink-0 text-red-700" />
              We couldn’t load this resume. Try again.
            </p>
            <Button variant="outline" className="mt-4" onClick={onRetry}>
              Try Again
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}

export default function ApplicantViewer({
  open,
  onOpenChange,
  listing,
  index,
  sortLabel,
  mode,
  highlight,
  onModeChange,
  onNavigate,
  link,
  onRetryLink,
  requirements,
  onRetryRequirements,
  onDecided,
  onStale,
  onCloseAutoFocus,
}: ApplicantViewerProps) {
  const [pending, setPending] = useState(false);
  const [serverError, setServerError] = useState<{ applicationId: number; message: string } | null>(null);
  const focusTarget = useRef<FocusTarget | null>(null);
  const scrollArea = useRef<HTMLDivElement>(null);
  const formSection = useRef<HTMLDivElement>(null);

  const applicant = listing.applicants[index];
  const total = listing.applicants.length;
  const submitted = applicant.status === "submitted";
  const shownMode = submitted ? mode : "summary";
  const error = serverError?.applicationId === applicant.application_id ? serverError.message : null;
  const isFirst = index === 0;
  const isLast = index === total - 1;

  useEffect(() => {
    const area = scrollArea.current;
    const form = formSection.current;
    if (shownMode === "summary" || !area || !form) return;
    const top = area.scrollTop + form.getBoundingClientRect().top - area.getBoundingClientRect().top;
    area.scrollTo({ top, behavior: scrollBehaviour() });
  }, [shownMode]);

  function focusWhen(target: FocusTarget) {
    return (element: HTMLElement | null) => {
      if (element && focusTarget.current === target) {
        focusTarget.current = null;
        element.focus();
      }
    };
  }

  function changeOpen(next: boolean) {
    if (pending) return;
    onOpenChange(next);
  }

  function navigate(next: number) {
    if (pending || next < 0 || next >= total) return;
    setServerError(null);
    onNavigate(listing.applicants[next].application_id);
  }

  function startDecision(kind: "accept" | "reject") {
    setServerError(null);
    onModeChange(kind);
  }

  function back() {
    focusTarget.current = mode === "summary" ? null : mode;
    setServerError(null);
    onModeChange("summary");
  }

  async function decide(decision: Decision) {
    if (pending) return;
    const deciding = applicant;
    setPending(true);
    setServerError(null);
    try {
      const result = await decideApplication(deciding.application_id, decision);
      setPending(false);
      focusTarget.current = "banner";
      onModeChange("summary");
      onDecided(deciding, result);
    } catch (failure) {
      setPending(false);
      setServerError({ applicationId: deciding.application_id, message: getApiErrorMessage(failure) });
      if (failure instanceof ApiError && (failure.status === 404 || failure.status === 409)) {
        focusTarget.current = "alert";
        onStale();
      }
    }
  }

  function openAutoFocus(event: Event) {
    event.preventDefault();
    if (event.currentTarget instanceof HTMLElement) event.currentTarget.focus();
  }

  function interactOutside(event: Event) {
    if (pending || shownMode !== "summary") event.preventDefault();
  }

  return (
    <Dialog open={open} onOpenChange={changeOpen}>
      <DialogContent
        showCloseButton={false}
        onOpenAutoFocus={openAutoFocus}
        onCloseAutoFocus={onCloseAutoFocus}
        onInteractOutside={interactOutside}
        className="flex h-[calc(100dvh-4rem)] max-h-215 flex-col gap-0 overflow-hidden p-0 sm:max-w-280"
      >
        <div className="flex shrink-0 items-center gap-3 border-b px-6 py-3">
          <div className="flex min-w-0 flex-1 items-baseline">
            <DialogTitle className="shrink-0 text-base font-semibold text-nowrap tabular-nums">
              Applicant {formatCount(index + 1)} of {formatCount(total)}
            </DialogTitle>
            <DialogDescription className="flex min-w-0 items-baseline text-base text-muted-foreground">
              <span aria-hidden="true" className="shrink-0 whitespace-pre">
                {" · "}
              </span>
              <span className="sr-only">, </span>
              <span title={listing.title} className="min-w-0 truncate">
                {listing.title}
              </span>
              <span aria-hidden="true" className="shrink-0 whitespace-pre">
                {" · "}
              </span>
              <span className="sr-only">, </span>
              <span className="shrink-0 text-nowrap">{sortLabel}</span>
            </DialogDescription>
          </div>
          <Button
            type="button"
            variant="outline"
            aria-disabled={isFirst || pending || undefined}
            className={unavailable}
            onClick={() => navigate(index - 1)}
          >
            <ChevronLeft aria-hidden="true" />
            <span>
              Previous<span className="sr-only"> applicant</span>
            </span>
          </Button>
          <Button
            type="button"
            variant="outline"
            aria-disabled={isLast || pending || undefined}
            className={unavailable}
            onClick={() => navigate(index + 1)}
          >
            <span>
              Next<span className="sr-only"> applicant</span>
            </span>
            <ChevronRight aria-hidden="true" />
          </Button>
          <DialogClose asChild>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              aria-label="Close"
              aria-disabled={pending || undefined}
              className={unavailable}
            >
              <XIcon aria-hidden="true" />
            </Button>
          </DialogClose>
        </div>

        <div className="flex min-h-0 flex-1">
          <div className="flex w-100 shrink-0 flex-col border-r">
            <div
              key={applicant.application_id}
              ref={scrollArea}
              className="min-h-0 flex-1 scroll-pb-24 overflow-y-auto overscroll-contain p-6"
            >
              <div className="flex gap-3 border-b pb-5">
                <ApplicantAvatar name={applicant.candidate_name} size="lg" />
                <div className="min-w-0">
                  <p translate="no" className="text-lg font-semibold wrap-anywhere">
                    {applicant.candidate_name}
                  </p>
                  <a href={`mailto:${applicant.candidate_email}`} translate="no" className={emailLink}>
                    <Mail aria-hidden="true" className="mt-0.5 size-4 shrink-0 self-start" />
                    <span className="min-w-0 wrap-anywhere">{applicant.candidate_email}</span>
                  </a>
                  <p className="mt-0.5 text-sm text-muted-foreground tabular-nums">
                    Applied <time dateTime={applicant.applied_at}>{formatDate(applicant.applied_at)}</time>
                  </p>
                </div>
              </div>

              <div className="border-b py-5">
                <div className="flex items-end justify-between gap-3">
                  <h3 className="pb-1 text-sm font-semibold">Match Score</h3>
                  <p className="font-mono text-3xl font-semibold tabular-nums">
                    {formatPercent(applicant.match.percent)}
                  </p>
                </div>
                <MatchScoreBar percent={applicant.match.percent} className="mt-2" />
                <p className="mt-3 text-sm tabular-nums">{evidencedText(applicant.match)}</p>
                <p className="mt-1 text-sm text-muted-foreground">
                  Found by automated matching of the submitted resume. It shows what the resume evidences, not the
                  candidate’s ability.
                </p>
              </div>

              <div className="pt-5">
                <ApplicantRequirements
                  requirements={requirements}
                  highlight={highlight}
                  onRetry={onRetryRequirements}
                />
              </div>

              {shownMode !== "summary" && (
                <div ref={formSection} className="mt-6 border-t pt-5">
                  <DecisionForm
                    key={`${applicant.application_id}-${shownMode}`}
                    kind={shownMode}
                    email={applicant.candidate_email}
                    pending={pending}
                    serverError={error}
                    onSubmit={(decision) => void decide(decision)}
                    onBack={back}
                  />
                </div>
              )}
            </div>

            {shownMode === "summary" && (
              <div className="shrink-0 space-y-3 border-t px-6 py-4">
                {error && <FormAlert ref={focusWhen("alert")} message={error} />}
                {applicant.status === "submitted" ? (
                  <div className="grid grid-cols-2 gap-3">
                    <Button
                      ref={focusWhen("accept")}
                      type="button"
                      variant="outline"
                      className="text-primary hover:text-primary-hover"
                      onClick={() => startDecision("accept")}
                    >
                      <CircleCheck aria-hidden="true" />
                      Accept
                    </Button>
                    <Button
                      ref={focusWhen("reject")}
                      type="button"
                      variant="outline"
                      onClick={() => startDecision("reject")}
                    >
                      <CircleX aria-hidden="true" />
                      Reject
                    </Button>
                  </div>
                ) : (
                  <DecisionBanner ref={focusWhen("banner")} status={applicant.status} decidedAt={applicant.decided_at} />
                )}
              </div>
            )}
          </div>

          <ResumePane applicant={applicant} link={link} onRetry={onRetryLink} />
        </div>
      </DialogContent>
    </Dialog>
  );
}

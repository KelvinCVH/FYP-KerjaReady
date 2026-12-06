import { useCallback, useId, useRef, useState } from "react";
import { Link } from "react-router";
import { Check, FileText, Lock, Send } from "lucide-react";
import { toast } from "sonner";
import FormAlert from "@/components/auth/FormAlert";
import LoadingButton from "@/components/LoadingButton";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { useApiData } from "@/hooks/useApiData";
import { ApiError, getApiErrorMessage } from "@/lib/apiClient";
import { formatDate } from "@/lib/formatDate";
import {
  applyToListing,
  getOpenListing,
  type Application,
  type AssessedResume,
  type OpenListingDetail,
} from "@/lib/listingApi";
import { formatPercent } from "@/lib/listingDetails";

export type ApplyOutcome = "applied" | "stale" | "cancelled";

type ApplyDialogProps = {
  listing: OpenListingDetail;
  resume: AssessedResume;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onApplied: (application: Application) => void;
  onClosed: (outcome: ApplyOutcome) => void;
};

const RECRUITER_SEES = [
  { icon: Check, text: "Your name, email address and this resume" },
  { icon: Check, text: "Your match score and which required skills your resume evidences" },
  { icon: Check, text: "An AI-written summary of the skill evidence in this resume" },
  { icon: Lock, text: "Your criterion ratings and learning roadmap stay private" },
];

function ResumeToSend({ listingId, resume }: { listingId: number; resume: AssessedResume }) {
  const headingId = useId();
  const load = useCallback(() => getOpenListing(String(listingId), true), [listingId]);
  const { state } = useApiData(load);
  const fresh = state.status === "ready" ? state.data : null;
  const shown = fresh?.resume ?? resume;
  const match = fresh?.listing.match;

  return (
    <div>
      <h3 id={headingId} className="text-sm font-semibold">
        Resume to Send
      </h3>
      <div
        role="group"
        aria-labelledby={headingId}
        className="mt-2 flex items-center gap-3 rounded-xl border bg-card px-4 py-3"
      >
        <span
          aria-hidden="true"
          className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-primary-subtle text-primary"
        >
          <FileText className="size-5" />
        </span>
        <div className="min-w-0 flex-1">
          <p translate="no" className="text-base font-medium break-words">
            {shown.file_name}
          </p>
          <div aria-live="polite">
            {state.status === "loading" ? (
              <Skeleton className="mt-1 h-4 w-48">
                <span className="sr-only">Loading match score…</span>
              </Skeleton>
            ) : (
              <p className="mt-0.5 text-sm text-muted-foreground tabular-nums">
                Assessed on <time dateTime={shown.assessed_at}>{formatDate(shown.assessed_at)}</time>
                {match && <> · {formatPercent(match.percent)} match</>}
              </p>
            )}
          </div>
        </div>
      </div>
      <p className="mt-2 text-sm text-muted-foreground">
        This is your latest assessed resume. To send a newer one,{" "}
        <Link
          to="/candidate/resume"
          className="rounded-sm font-medium text-primary underline-offset-4 outline-none hover:text-primary-hover hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card"
        >
          upload it on the Resume page
        </Link>{" "}
        first.
      </p>
    </div>
  );
}

export default function ApplyDialog({ listing, resume, open, onOpenChange, onApplied, onClosed }: ApplyDialogProps) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const outcome = useRef<ApplyOutcome>("cancelled");
  const recruiterHeadingId = useId();

  function changeOpen(next: boolean) {
    if (pending) return;
    if (!next) setError(null);
    onOpenChange(next);
  }

  async function submit() {
    if (pending) return;
    setPending(true);
    setError(null);
    try {
      const { applied_at } = await applyToListing(listing.listing_id);
      outcome.current = "applied";
      setPending(false);
      onApplied({ applied_at, status: "submitted" });
      onOpenChange(false);
      toast.success("Application sent", {
        description: (
          <>
            <span translate="no">{listing.company_name}</span> can now review your resume.
          </>
        ),
      });
    } catch (failure) {
      if (failure instanceof ApiError && (failure.status === 404 || failure.status === 409)) outcome.current = "stale";
      setError(getApiErrorMessage(failure));
      setPending(false);
    }
  }

  function closeAutoFocus(event: Event) {
    const settled = outcome.current;
    outcome.current = "cancelled";
    event.preventDefault();
    onClosed(settled);
  }

  return (
    <Dialog open={open} onOpenChange={changeOpen}>
      <DialogContent showCloseButton={false} className="gap-5 sm:max-w-[30rem]" onCloseAutoFocus={closeAutoFocus}>
        <DialogHeader className="pr-0">
          <DialogTitle className="text-balance">Apply for This Job?</DialogTitle>
          <DialogDescription className="break-words">
            <span className="text-foreground">{listing.title}</span> at{" "}
            <span translate="no">{listing.company_name}</span>
          </DialogDescription>
        </DialogHeader>

        <ResumeToSend listingId={listing.listing_id} resume={resume} />

        <div className="rounded-xl bg-background p-4">
          <h3 id={recruiterHeadingId} className="text-sm font-semibold">
            What the Recruiter Sees
          </h3>
          <ul aria-labelledby={recruiterHeadingId} className="mt-2 space-y-2 text-sm text-zinc-700">
            {RECRUITER_SEES.map(({ icon: Icon, text }) => (
              <li key={text} className="flex gap-2">
                <Icon aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
                <span>{text}</span>
              </li>
            ))}
          </ul>
        </div>

        <p className="text-sm text-muted-foreground">
          You can apply to each job once, and the resume you send stays with this application.
        </p>

        {error && <FormAlert message={error} />}

        <DialogFooter className="border-t-0 pt-1 pb-6">
          <DialogClose asChild>
            <Button
              variant="outline"
              aria-disabled={pending || undefined}
              className="aria-disabled:pointer-events-none aria-disabled:opacity-50"
            >
              Cancel
            </Button>
          </DialogClose>
          <LoadingButton pending={pending} pendingLabel="Submitting…" onClick={() => void submit()}>
            <span className="inline-flex items-center gap-2">
              <Send aria-hidden="true" />
              Submit Application
            </span>
          </LoadingButton>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

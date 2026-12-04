import { useRef, useState } from "react";
import { Link } from "react-router";
import { Send } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatDate } from "@/lib/formatDate";
import type { Application, AssessedResume, OpenListingDetail } from "@/lib/listingApi";
import { STATUS } from "@/lib/status";
import ApplyDialog, { type ApplyOutcome } from "./ApplyDialog";

type ApplyActionProps = {
  listing: OpenListingDetail;
  resume: AssessedResume | null;
  onApplied: (application: Application) => void;
  onStale: () => void;
};

const { variant: appliedVariant, icon: AppliedIcon } = STATUS.submitted;

export default function ApplyAction({ listing, resume, onApplied, onStale }: ApplyActionProps) {
  const [open, setOpen] = useState(false);
  const applyButton = useRef<HTMLButtonElement>(null);
  const viewApplications = useRef<HTMLAnchorElement>(null);
  const { application } = listing;

  function handleClosed(outcome: ApplyOutcome) {
    if (outcome === "applied") viewApplications.current?.focus();
    else if (outcome === "stale") onStale();
    else applyButton.current?.focus();
  }

  return (
    <div className="flex shrink-0 flex-col items-end gap-2">
      {application ? (
        <>
          <Badge variant={appliedVariant}>
            <AppliedIcon aria-hidden="true" />
            <span>
              Applied on{" "}
              <time dateTime={application.applied_at} className="tabular-nums">
                {formatDate(application.applied_at)}
              </time>
            </span>
          </Badge>
          <Link
            ref={viewApplications}
            to="/candidate/applications"
            className="relative rounded-md text-sm font-medium text-primary underline-offset-4 outline-none before:absolute before:-inset-x-1 before:-inset-y-3 before:content-[''] hover:text-primary-hover hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card"
          >
            View Applications
          </Link>
        </>
      ) : resume === null ? (
        <p className="max-w-50 text-right text-sm text-muted-foreground">You need an assessed resume to apply.</p>
      ) : (
        <Button ref={applyButton} type="button" aria-haspopup="dialog" onClick={() => setOpen(true)}>
          <Send aria-hidden="true" />
          Apply
        </Button>
      )}
      {resume !== null && (
        <ApplyDialog
          listing={listing}
          resume={resume}
          open={open}
          onOpenChange={setOpen}
          onApplied={onApplied}
          onClosed={handleClosed}
        />
      )}
    </div>
  );
}

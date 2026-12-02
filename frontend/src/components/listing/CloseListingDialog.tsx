import { useRef, useState } from "react";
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
import { getApiErrorMessage } from "@/lib/apiClient";
import { closeListing, type ListingSummary } from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";

type CloseListingDialogProps = {
  listing: ListingSummary | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onClosed: (listingId: number) => void;
  onReturnFocus: (closedId: number | null) => void;
};

function keptText(count: number) {
  if (count === 0) return "";
  return count === 1 ? " Its 1 application is kept." : ` Its ${formatCount(count)} applications are kept.`;
}

export default function CloseListingDialog({
  listing,
  open,
  onOpenChange,
  onClosed,
  onReturnFocus,
}: CloseListingDialogProps) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const closedId = useRef<number | null>(null);

  function changeOpen(next: boolean) {
    if (pending) return;
    if (!next) setError(null);
    onOpenChange(next);
  }

  async function confirm() {
    if (!listing || pending) return;
    setPending(true);
    setError(null);
    try {
      await closeListing(listing.listing_id);
      closedId.current = listing.listing_id;
      setPending(false);
      onClosed(listing.listing_id);
    } catch (failure) {
      setError(getApiErrorMessage(failure));
      setPending(false);
    }
  }

  function returnFocus(event: Event) {
    const id = closedId.current;
    closedId.current = null;
    event.preventDefault();
    onReturnFocus(id);
  }

  return (
    <Dialog open={open} onOpenChange={changeOpen}>
      <DialogContent showCloseButton={false} className="sm:max-w-md" onCloseAutoFocus={returnFocus}>
        <DialogHeader className="pr-0">
          <DialogTitle>Close This Listing?</DialogTitle>
          <DialogDescription>
            <span className="font-medium break-words text-foreground">{listing?.title}</span> will no longer be shown
            to candidates, and it can’t be reopened.{keptText(listing?.applicant_count ?? 0)}
          </DialogDescription>
        </DialogHeader>
        {error && <FormAlert message={error} />}
        <DialogFooter className="border-t-0 pt-2 pb-6">
          <DialogClose asChild>
            <Button
              variant="outline"
              aria-disabled={pending || undefined}
              className="aria-disabled:pointer-events-none aria-disabled:opacity-50"
            >
              Keep Open
            </Button>
          </DialogClose>
          <LoadingButton
            variant="destructive"
            pending={pending}
            pendingLabel="Closing…"
            onClick={() => void confirm()}
          >
            Close Listing
          </LoadingButton>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

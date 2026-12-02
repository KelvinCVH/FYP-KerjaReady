import { useRef, useState } from "react";
import { Link } from "react-router";
import { Briefcase, Plus } from "lucide-react";
import { toast } from "sonner";
import CloseListingDialog from "@/components/listing/CloseListingDialog";
import ListingRow from "@/components/listing/ListingRow";
import ListingsSkeleton from "@/components/listing/ListingsSkeleton";
import ProfileLoadError from "@/components/profile/ProfileLoadError";
import { sectionIconTile } from "@/components/profile/styles";
import { Button } from "@/components/ui/button";
import { useApiData } from "@/hooks/useApiData";
import { usePageTitle } from "@/hooks/usePageTitle";
import { getListings, type ListingSummary } from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";

const LOAD_FAILED = "We couldn’t load your listings. Try again.";
const countChip = "rounded-lg bg-muted px-2 py-0.5 text-sm font-medium text-muted-foreground tabular-nums";

function CreateListingButton() {
  return (
    <Button asChild>
      <Link to="/recruiter/listings/new">
        <Plus aria-hidden="true" />
        Create Listing
      </Link>
    </Button>
  );
}

export default function ListingsPage() {
  usePageTitle("Listings | KerjaReady");

  const { state, retry, setData } = useApiData(getListings);
  const [closing, setClosing] = useState<ListingSummary | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const triggers = useRef(new Map<number, HTMLButtonElement>());
  const closeButton = useRef<HTMLButtonElement | null>(null);

  const listings = state.status === "ready" ? state.data : [];
  const openCount = listings.filter((listing) => listing.status === "open").length;
  const closedCount = listings.length - openCount;
  const showCreate = state.status === "error" || listings.length > 0;

  function triggerRef(listingId: number) {
    return (element: HTMLButtonElement | null) => {
      if (element) triggers.current.set(listingId, element);
      else triggers.current.delete(listingId);
    };
  }

  function askToClose(listing: ListingSummary, button: HTMLButtonElement) {
    closeButton.current = button;
    setClosing(listing);
    setDialogOpen(true);
  }

  function returnFocus(closedId: number | null) {
    if (closedId === null) closeButton.current?.focus();
    else triggers.current.get(closedId)?.focus();
  }

  function markClosed(listingId: number) {
    setData((current) =>
      current.map((listing) => (listing.listing_id === listingId ? { ...listing, status: "closed" } : listing)),
    );
    setDialogOpen(false);
    toast.success("Listing closed");
  }

  function renderContent() {
    if (state.status === "loading") return <ListingsSkeleton />;
    if (state.status === "error") {
      return (
        <ProfileLoadError
          status={state.httpStatus}
          message={state.httpStatus === 503 ? state.message : LOAD_FAILED}
          onRetry={retry}
        />
      );
    }

    return (
      <section aria-labelledby="your-listings-heading" className="rounded-xl border bg-card">
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 border-b px-6 py-4">
          <div className="flex items-center gap-2">
            <h2 id="your-listings-heading" className="text-xl font-semibold">
              Your Listings
            </h2>
            <span aria-hidden="true" className={countChip}>
              {formatCount(listings.length)}
            </span>
          </div>
          {listings.length > 0 && (
            <p className="text-sm text-muted-foreground tabular-nums">
              {formatCount(openCount)} open<span aria-hidden="true"> · </span>
              <span className="sr-only">, </span>
              {formatCount(closedCount)} closed
            </p>
          )}
        </div>

        {listings.length > 0 ? (
          <ul
            aria-label={`${listings.length} ${listings.length === 1 ? "listing" : "listings"}`}
            className="divide-y"
          >
            {listings.map((listing) => (
              <ListingRow
                key={listing.listing_id}
                listing={listing}
                triggerRef={triggerRef(listing.listing_id)}
                onClose={(button) => askToClose(listing, button)}
              />
            ))}
          </ul>
        ) : (
          <div className="flex flex-col items-center px-6 py-14 text-center">
            <div className={`${sectionIconTile} bg-primary-subtle text-primary`}>
              <Briefcase aria-hidden="true" />
            </div>
            <p className="mt-4 text-base font-medium">You have no listings yet</p>
            <p className="mt-1 max-w-md text-sm text-muted-foreground">
              Create a listing to show a job to candidates who target its role.
            </p>
            <div className="mt-5">
              <CreateListingButton />
            </div>
          </div>
        )}
      </section>
    );
  }

  return (
    <div className="max-w-5xl">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between sm:gap-8">
        <div className="min-w-0">
          <h1 className="text-2xl font-semibold text-balance">Listings</h1>
          <p className="mt-2 max-w-[65ch] text-base leading-relaxed text-muted-foreground">
            Manage your job listings. Open listings are shown to candidates who target their role.
          </p>
        </div>
        {showCreate && (
          <div className="shrink-0">
            <CreateListingButton />
          </div>
        )}
      </div>
      <p role="status" className="sr-only">
        {state.status === "loading" ? "Loading your listings…" : ""}
      </p>
      <div className="mt-6">{renderContent()}</div>

      <CloseListingDialog
        listing={closing}
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        onClosed={markClosed}
        onReturnFocus={returnFocus}
      />
    </div>
  );
}

import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { Briefcase, Plus } from "lucide-react";
import { toast } from "sonner";
import ApplicantSortSelect from "@/components/applicants/ApplicantSortSelect";
import ApplicantsSkeleton from "@/components/applicants/ApplicantsSkeleton";
import ApplicantViewer, { type ViewerMode } from "@/components/applicants/ApplicantViewer";
import ListingApplicants from "@/components/applicants/ListingApplicants";
import ProfileLoadError from "@/components/profile/ProfileLoadError";
import { sectionIconTile } from "@/components/profile/styles";
import { Button } from "@/components/ui/button";
import { useApiData } from "@/hooks/useApiData";
import { useApplicantInsights } from "@/hooks/useApplicantInsights";
import { useApplicantRequirements } from "@/hooks/useApplicantRequirements";
import { usePageTitle } from "@/hooks/usePageTitle";
import { useResumeLinks } from "@/hooks/useResumeLinks";
import { DATE_APPLIED, sortApplicants, sortLabel, type ApplicantSort } from "@/lib/applicantSort";
import type { InsightSkill } from "@/lib/insightText";
import {
  getRecruiterApplications,
  isListingId,
  type Applicant,
  type DecisionResult,
  type ListingWithApplicants,
} from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";

const LOAD_FAILED = "We couldn’t load your applications. Try again.";
const NO_LISTINGS: ListingWithApplicants[] = [];

type Viewing = { listingId: number; applicationId: number; mode: ViewerMode; highlight: InsightSkill | null };
type Opener = { element: HTMLElement; applicationId: number };

function CountSeparator() {
  return (
    <>
      <span aria-hidden="true"> · </span>
      <span className="sr-only">, </span>
    </>
  );
}

function plural(count: number, one: string, many: string) {
  return `${formatCount(count)} ${count === 1 ? one : many}`;
}

function withDecision(listings: ListingWithApplicants[], applicationId: number, result: DecisionResult) {
  return listings.map((listing) => ({
    ...listing,
    applicants: listing.applicants.map((applicant) =>
      applicant.application_id === applicationId
        ? { ...applicant, status: result.status, decided_at: result.decided_at }
        : applicant,
    ),
  }));
}

export default function RecruiterApplicationsPage() {
  usePageTitle("Applications | KerjaReady");

  const { state, retry, refresh, setData } = useApiData(getRecruiterApplications);
  const [searchParams] = useSearchParams();
  const [sort, setSort] = useState<ApplicantSort>(DATE_APPLIED);
  const [toggled, setToggled] = useState<ReadonlyMap<number, boolean>>(() => new Map());
  const [viewing, setViewing] = useState<Viewing | null>(null);
  const [viewerOpen, setViewerOpen] = useState(false);
  const triggers = useRef(new Map<number, HTMLButtonElement>());
  const viewButtons = useRef(new Map<number, HTMLButtonElement>());
  const opener = useRef<Opener | null>(null);
  const scrolled = useRef(false);

  const loaded = state.status === "ready" ? state.data : NO_LISTINGS;
  const insights = useApplicantInsights(loaded, setData, refresh);
  const listings = loaded.map((listing) => ({
    ...listing,
    applicantCount: listing.applicants.length,
    toReview: listing.applicants.filter((applicant) => applicant.status === "submitted").length,
    applicants: sortApplicants(listing.applicants, sort),
  }));
  const requested = searchParams.get("listing");
  const requestedId = requested !== null && isListingId(requested) ? Number(requested) : null;
  const targetId = listings.some((listing) => listing.listing_id === requestedId) ? requestedId : null;
  const firstOpenId = targetId ?? listings[0]?.listing_id ?? null;
  const applicantCount = listings.reduce((sum, listing) => sum + listing.applicantCount, 0);
  const toReview = listings.reduce((sum, listing) => sum + listing.toReview, 0);

  const viewedListing = viewing ? listings.find((listing) => listing.listing_id === viewing.listingId) : undefined;
  const viewedIndex =
    viewing && viewedListing
      ? viewedListing.applicants.findIndex((applicant) => applicant.application_id === viewing.applicationId)
      : -1;
  const showViewer = viewedListing !== undefined && viewedIndex >= 0;
  const shownId = viewerOpen && showViewer && viewing ? viewing.applicationId : null;
  const resumeLinks = useResumeLinks(shownId);
  const requirements = useApplicantRequirements(shownId);

  useEffect(() => {
    if (targetId === null || scrolled.current) return;
    scrolled.current = true;
    const trigger = triggers.current.get(targetId);
    if (!trigger) return;
    trigger.focus({ preventScroll: true });
    trigger.closest("section")?.scrollIntoView({ block: "start" });
  }, [targetId]);

  function isOpen(listingId: number) {
    return toggled.get(listingId) ?? listingId === firstOpenId;
  }

  function setOpen(listingId: number, open: boolean) {
    setToggled((current) => new Map(current).set(listingId, open));
  }

  function triggerRef(listingId: number) {
    return (element: HTMLButtonElement | null) => {
      if (element) triggers.current.set(listingId, element);
      else triggers.current.delete(listingId);
    };
  }

  function viewButtonRef(applicationId: number) {
    return (element: HTMLButtonElement | null) => {
      if (element) viewButtons.current.set(applicationId, element);
      else viewButtons.current.delete(applicationId);
    };
  }

  function openApplicant(listingId: number, applicant: Applicant, button: HTMLButtonElement, skill?: InsightSkill) {
    opener.current = { element: button, applicationId: applicant.application_id };
    resumeLinks.select(applicant.application_id);
    requirements.select(applicant.application_id);
    setViewing({ listingId, applicationId: applicant.application_id, mode: "summary", highlight: skill ?? null });
    setViewerOpen(true);
  }

  function showApplicant(applicationId: number) {
    resumeLinks.select(applicationId);
    requirements.select(applicationId);
    setViewing((current) => current && { ...current, applicationId, mode: "summary", highlight: null });
  }

  function markDecided(applicant: Applicant, result: DecisionResult) {
    setData((current) => withDecision(current, applicant.application_id, result));
    toast.success(result.status === "accepted" ? "Application accepted" : "Application rejected", {
      description: (
        <>
          <span translate="no">{applicant.candidate_name}</span> can see the decision on their Applications page.
        </>
      ),
    });
  }

  function returnFocus(event: Event) {
    event.preventDefault();
    const shownId = viewing?.applicationId;
    const from = opener.current;
    if (from && from.applicationId === shownId && from.element.isConnected) from.element.focus();
    else if (shownId !== undefined) viewButtons.current.get(shownId)?.focus();
  }

  function renderContent() {
    if (state.status === "loading") return <ApplicantsSkeleton />;
    if (state.status === "error") {
      return (
        <ProfileLoadError
          status={state.httpStatus}
          message={state.httpStatus === 503 ? state.message : LOAD_FAILED}
          onRetry={retry}
        />
      );
    }

    if (listings.length === 0) {
      return (
        <div className="flex flex-col items-center rounded-xl border bg-card px-6 py-14 text-center">
          <div className={`${sectionIconTile} bg-primary-subtle text-primary`}>
            <Briefcase aria-hidden="true" />
          </div>
          <h2 className="mt-4 text-base font-medium text-balance">You have no listings yet</h2>
          <p className="mt-1 max-w-md text-sm text-muted-foreground">
            Create a listing to start receiving applications.
          </p>
          <div className="mt-5">
            <Button asChild>
              <Link to="/recruiter/listings/new">
                <Plus aria-hidden="true" />
                Create Listing
              </Link>
            </Button>
          </div>
        </div>
      );
    }

    return (
      <div className="space-y-4">
        {listings.map((listing) => (
          <ListingApplicants
            key={listing.listing_id}
            listing={listing}
            applicantCount={listing.applicantCount}
            toReview={listing.toReview}
            sort={sort}
            open={isOpen(listing.listing_id)}
            onOpenChange={(open) => setOpen(listing.listing_id, open)}
            triggerRef={triggerRef(listing.listing_id)}
            viewButtonRef={viewButtonRef}
            onOpenApplicant={(applicant, button, skill) => openApplicant(listing.listing_id, applicant, button, skill)}
            insights={insights}
          />
        ))}
      </div>
    );
  }

  return (
    <div className="max-w-5xl">
      <h1 className="text-2xl font-semibold text-balance">Applications</h1>
      <p className="mt-2 max-w-[65ch] text-base leading-relaxed text-muted-foreground">
        Review applicants for each of your listings. Listings are newest first.
      </p>
      {listings.length > 0 && (
        <div className="mt-3 flex min-h-11 items-center justify-between gap-4">
          <p className="text-sm text-muted-foreground tabular-nums">
            {plural(listings.length, "listing", "listings")}
            <CountSeparator />
            {plural(applicantCount, "applicant", "applicants")}
            <CountSeparator />
            {formatCount(toReview)} to review
          </p>
          {applicantCount > 0 && <ApplicantSortSelect sort={sort} onSortChange={setSort} />}
        </div>
      )}
      <p role="status" className="sr-only">
        {state.status === "loading" ? "Loading applications…" : insights.announcement}
      </p>
      <div className="mt-6">{renderContent()}</div>

      {showViewer && viewing && (
        <ApplicantViewer
          open={viewerOpen}
          onOpenChange={setViewerOpen}
          listing={viewedListing}
          index={viewedIndex}
          sortLabel={sortLabel(sort)}
          mode={viewing.mode}
          highlight={viewing.highlight}
          onModeChange={(mode) => setViewing((current) => current && { ...current, mode })}
          onNavigate={showApplicant}
          link={resumeLinks.link}
          onRetryLink={() => resumeLinks.select(viewing.applicationId)}
          requirements={requirements.requirements}
          onRetryRequirements={() => requirements.select(viewing.applicationId)}
          onDecided={markDecided}
          onStale={refresh}
          onCloseAutoFocus={returnFocus}
        />
      )}
    </div>
  );
}

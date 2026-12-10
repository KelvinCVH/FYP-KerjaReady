import { useState } from "react";
import { Link } from "react-router";
import { Plus } from "lucide-react";
import NextStepPanel from "@/components/dashboard/NextStepPanel";
import ApplicantsByListing from "@/components/dashboard/recruiter/ApplicantsByListing";
import ApplicationsReceived from "@/components/dashboard/recruiter/ApplicationsReceived";
import FeatureTiles from "@/components/dashboard/recruiter/FeatureTiles";
import LatestApplicants from "@/components/dashboard/recruiter/LatestApplicants";
import SummaryTiles from "@/components/dashboard/recruiter/SummaryTiles";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useApiData } from "@/hooks/useApiData";
import { usePageTitle } from "@/hooks/usePageTitle";
import { getListings, getRecruiterApplications } from "@/lib/listingApi";
import { loadingAnnouncement, retryFailed } from "@/lib/loaded";
import { getRecruiterProfile } from "@/lib/profileApi";
import { recruiterNextStep } from "@/lib/recruiterNextStep";

const SUMMARY = "Your listings and applicants at a glance.";

// Everything a recruiter can do, how their listings and applicants stand, and what to do next (KR-240). Read-only.
export default function RecruiterDashboardPage() {
  usePageTitle("Dashboard | KerjaReady");

  // Read once, so every count of days ends on the same one
  const [today] = useState(() => new Date());
  const profile = useApiData(getRecruiterProfile);
  const listings = useApiData(getListings);
  const applications = useApiData(getRecruiterApplications);
  const announcement = loadingAnnouncement([profile, listings, applications]);
  const next = recruiterNextStep(listings.state, applications.state);

  function renderSubtitle() {
    if (profile.state.status === "loading") {
      return (
        <div aria-hidden="true" className="mt-2 flex h-6.5 items-center">
          <Skeleton className="h-5 w-96" />
        </div>
      );
    }
    if (profile.state.status === "error") {
      return (
        <div className="mt-2 flex items-center gap-2">
          <p className="text-base text-muted-foreground">
            Couldn’t load your company name.
          </p>
          <Button
            type="button"
            variant="ghost"
            className="-my-2.5 px-2 text-primary hover:text-primary-hover"
            onClick={profile.retry}
          >
            <span>
              Try Again<span className="sr-only">: your company name</span>
            </span>
          </Button>
        </div>
      );
    }
    const company = profile.state.data.company_name;
    return (
      <p className="mt-2 text-base leading-relaxed text-muted-foreground wrap-anywhere">
        {company && (
          <>
            <span translate="no">{company}</span>
            <span aria-hidden="true"> · </span>
            <span className="sr-only">. </span>
          </>
        )}
        {SUMMARY}
      </p>
    );
  }

  return (
    <div className="max-w-5xl">
      <div className="flex items-end justify-between gap-8">
        <div className="min-w-0">
          <h1 className="text-2xl font-semibold text-balance">Dashboard</h1>
          {renderSubtitle()}
        </div>
        <Button asChild variant="outline">
          <Link to="/recruiter/listings/new">
            <Plus aria-hidden="true" />
            Create Listing
          </Link>
        </Button>
      </div>
      <p role="status" className="sr-only">
        {announcement}
      </p>
      <div className="mt-6 space-y-5">
        <NextStepPanel
          state={next}
          onRetry={() => retryFailed([listings, applications])}
          heading="h2"
          className="rounded-xl border border-emerald-100"
        />
        <SummaryTiles listings={listings} applications={applications} today={today} />
        <div className="grid grid-cols-12 gap-5">
          <ApplicantsByListing applications={applications} />
          <ApplicationsReceived applications={applications} today={today} />
          <LatestApplicants applications={applications} />
          <FeatureTiles />
        </div>
      </div>
    </div>
  );
}

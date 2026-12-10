import { ChartBar } from "lucide-react";
import ChartLegend from "@/components/dashboard/ChartLegend";
import type { ChartPart } from "@/components/dashboard/chartTones";
import DashboardCard from "@/components/dashboard/DashboardCard";
import EmptyPanel from "@/components/dashboard/EmptyPanel";
import SectionWait from "@/components/dashboard/SectionWait";
import SplitBar from "@/components/dashboard/SplitBar";
import StatusBadge from "@/components/StatusBadge";
import { Skeleton } from "@/components/ui/skeleton";
import { applicantsByListing, plural, type StatusCounts } from "@/lib/dashboardStats";
import type { ListingWithApplicants } from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";
import { dataOf, type Loaded } from "@/lib/loaded";
import { STATUS } from "@/lib/status";

function chartParts(counts: StatusCounts): ChartPart[] {
  return [
    { label: "Awaiting decision", value: counts.submitted, tone: "pending" },
    { label: "Accepted", value: counts.accepted, tone: "done" },
    { label: "Rejected", value: counts.rejected, tone: "declined" },
  ];
}

function ListingsSkeleton() {
  return (
    <div className="space-y-5">
      <Skeleton className="h-5 w-72" />
      {Array.from({ length: 4 }, (_, index) => (
        <Skeleton key={index} className="h-9 w-full" />
      ))}
    </div>
  );
}

function ListingBars({ listings }: { listings: ListingWithApplicants[] }) {
  const { rows, total, largest } = applicantsByListing(listings);

  return (
    <>
      <ChartLegend
        items={[
          { label: "Awaiting decision", tone: "pending" },
          { label: "Accepted", tone: "done" },
          { label: "Rejected", tone: "declined" },
        ]}
      />
      <ul className="mt-4 space-y-4">
        {rows.map(({ listing, total: applicants, counts }) => (
          <li
            key={listing.listing_id}
            className="grid grid-cols-[minmax(0,11rem)_minmax(0,1fr)_5.5rem] items-center gap-4 text-sm"
          >
            <div className="min-w-0">
              <p title={listing.title} className="truncate font-medium">
                {listing.title}
              </p>
              <p className="mt-0.5 flex items-center gap-2 text-muted-foreground tabular-nums">
                <StatusBadge {...STATUS[listing.status]} />
                <span className="whitespace-nowrap">{plural(applicants, "applicant", "applicants")}</span>
              </p>
            </div>
            <div className="flex h-8 items-center border-l border-chart-pending">
              <SplitBar
                label={`${counts.submitted} awaiting a decision, ${counts.accepted} accepted, ${counts.rejected} rejected`}
                parts={chartParts(counts)}
                width={(applicants / largest) * 100}
                className="h-3.5"
              />
            </div>
            <p className="text-right font-medium tabular-nums">
              {counts.submitted > 0 ? `${formatCount(counts.submitted)} awaiting` : "All decided"}
            </p>
          </li>
        ))}
      </ul>
      {total > rows.length && (
        <p className="mt-4 text-sm text-muted-foreground">
          Showing the {rows.length} newest of {formatCount(total)} listings with applicants.
        </p>
      )}
    </>
  );
}

export default function ApplicantsByListing({ applications }: { applications: Loaded<ListingWithApplicants[]> }) {
  const listings = dataOf(applications);
  const hasApplicants = listings?.some((listing) => listing.applicants.length > 0) ?? false;

  function renderContent() {
    if (!listings) {
      return <SectionWait name="applicants by listing" inputs={[applications]} skeleton={<ListingsSkeleton />} />;
    }
    if (hasApplicants) return <ListingBars listings={listings} />;
    const open = listings.some((listing) => listing.status === "open");
    return (
      <EmptyPanel
        title="No Applicants Yet"
        needs={[{ label: "Open listing", met: open, to: "/recruiter/listings/new" }]}
      >
        Each listing appears here with its applicants once candidates apply.
      </EmptyPanel>
    );
  }

  return (
    <DashboardCard
      icon={<ChartBar aria-hidden="true" />}
      title="Applicants by Listing"
      description="Where each listing’s applicants stand, newest listing first."
      action={listings && listings.length > 0 ? { label: "View Listings", to: "/recruiter/listings" } : undefined}
      className="col-span-7"
    >
      {renderContent()}
    </DashboardCard>
  );
}

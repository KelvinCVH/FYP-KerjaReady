import { Briefcase } from "lucide-react";
import BigCount from "@/components/dashboard/BigCount";
import DashboardCard from "@/components/dashboard/DashboardCard";
import EmptyPanel from "@/components/dashboard/EmptyPanel";
import SectionWait from "@/components/dashboard/SectionWait";
import CompanyTile from "@/components/jobs/CompanyTile";
import { Skeleton } from "@/components/ui/skeleton";
import { RECENT_DAYS, roleListings } from "@/lib/dashboardStats";
import { formatDayMonth } from "@/lib/formatDate";
import type { OpenListing, OpenListings } from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";
import { dataOf, type Loaded } from "@/lib/loaded";
import type { CandidateProfile } from "@/lib/profileApi";

type JobsSectionProps = {
  profile: Loaded<CandidateProfile>;
  listings: Loaded<OpenListings>;
  today: Date;
};

function SmallCount({ count, children }: { count: number; children: string }) {
  return (
    <div className="rounded-lg bg-background p-3">
      <p className="text-xl font-semibold">{formatCount(count)}</p>
      <p className="text-sm text-muted-foreground">{children}</p>
    </div>
  );
}

function ListingLine({ listing }: { listing: OpenListing }) {
  return (
    <li className="flex items-center gap-3 text-sm">
      <CompanyTile company={listing.company_name} size="sm" />
      <div className="min-w-0 flex-1">
        <p title={listing.title} className="truncate font-medium">
          {listing.title}
        </p>
        <p translate="no" title={listing.company_name} className="truncate text-muted-foreground">
          {listing.company_name}
        </p>
      </div>
      <p className="shrink-0 text-muted-foreground tabular-nums">
        <span className="sr-only">Posted </span>
        <time dateTime={listing.posted_at}>{formatDayMonth(listing.posted_at)}</time>
      </p>
    </li>
  );
}

function JobsSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-8 w-48" />
      <div className="grid grid-cols-2 gap-2">
        <Skeleton className="h-20" />
        <Skeleton className="h-20" />
      </div>
      {Array.from({ length: 3 }, (_, index) => (
        <Skeleton key={index} className="h-9 w-full" />
      ))}
    </div>
  );
}

export default function JobsSection({ profile, listings, today }: JobsSectionProps) {
  const account = dataOf(profile);
  const page = dataOf(listings);
  const role = account?.target_role?.title;

  function renderContent() {
    if (account && !role) {
      return (
        <EmptyPanel title="Not Available Yet" needs={[{ label: "Target role", met: false, to: "/candidate/profile" }]}>
          See open listings from Malaysian employers for your target role.
        </EmptyPanel>
      );
    }
    if (!role || !page) {
      return <SectionWait name="your job listings" inputs={[profile, listings]} skeleton={<JobsSkeleton />} />;
    }

    const { open, recent, applied, newest } = roleListings(page.listings, role, today);
    return (
      <>
        <BigCount count={open}>{`open ${role} ${open === 1 ? "listing" : "listings"}`}</BigCount>
        {open === 0 ? (
          <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
            No recruiter has an open listing for this role yet. Check back soon.
          </p>
        ) : (
          <>
            <div className="mt-4 grid grid-cols-2 gap-2">
              <SmallCount count={recent}>{`Posted in the last ${RECENT_DAYS} days`}</SmallCount>
              <SmallCount count={applied}>Applied to</SmallCount>
            </div>
            <h3 className="mt-5 text-sm font-semibold text-muted-foreground">Newest Listings</h3>
            <ul className="mt-2 space-y-2.5">
              {newest.map((listing) => (
                <ListingLine key={listing.listing_id} listing={listing} />
              ))}
            </ul>
          </>
        )}
      </>
    );
  }

  return (
    <DashboardCard
      icon={<Briefcase aria-hidden="true" />}
      title="Jobs"
      description="Open listings for your target role."
      action={role && page ? { label: "Browse Jobs", to: "/candidate/jobs" } : undefined}
      className="col-span-4"
    >
      {renderContent()}
    </DashboardCard>
  );
}

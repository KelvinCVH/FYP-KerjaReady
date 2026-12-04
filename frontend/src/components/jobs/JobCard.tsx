import { Link } from "react-router";
import { Briefcase, MapPin } from "lucide-react";
import { cn } from "cn";
import StatusBadge from "@/components/StatusBadge";
import { formatDate } from "@/lib/formatDate";
import type { OpenListing } from "@/lib/listingApi";
import { formatPercent } from "@/lib/listingDetails";
import { employmentTypeLabel } from "@/lib/listingOptions";
import { STATUS } from "@/lib/status";
import CompanyTile from "./CompanyTile";

type JobCardProps = {
  listing: OpenListing;
  to: string;
  current?: "page" | "true";
  showRole: boolean;
};

export default function JobCard({ listing, to, current, showRole }: JobCardProps) {
  return (
    <li>
      <Link
        to={to}
        aria-current={current}
        className={cn(
          "flex gap-4 rounded-xl border bg-card p-4 outline-none transition-colors duration-150 hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background",
          current && "border-primary ring-1 ring-primary",
        )}
      >
        <CompanyTile company={listing.company_name} />
        <div className="min-w-0 flex-1">
          <p className="text-base font-semibold text-balance break-words">{listing.title}</p>
          <p translate="no" className="mt-0.5 text-sm break-words text-muted-foreground">
            {listing.company_name}
          </p>
          <p className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-sm text-muted-foreground">
            <span className="inline-flex items-center gap-1.5">
              <MapPin aria-hidden="true" className="size-4 shrink-0" />
              {listing.location}
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Briefcase aria-hidden="true" className="size-4 shrink-0" />
              {employmentTypeLabel(listing.employment_type)}
            </span>
          </p>
          <div className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-2 text-sm">
            {showRole && (
              <span className="rounded-lg bg-muted px-2 py-0.5 font-medium text-foreground">{listing.role_title}</span>
            )}
            {listing.match && (
              <span className="rounded-lg bg-emerald-50 px-1.5 py-0.5 font-medium text-emerald-800 tabular-nums">
                {formatPercent(listing.match.percent)} match
              </span>
            )}
            {listing.application && <StatusBadge {...STATUS.submitted} label="Applied" />}
            <span className="text-muted-foreground tabular-nums">
              Posted <time dateTime={listing.posted_at}>{formatDate(listing.posted_at)}</time>
            </span>
          </div>
        </div>
      </Link>
    </li>
  );
}

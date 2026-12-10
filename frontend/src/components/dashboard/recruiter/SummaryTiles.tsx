import type { ReactNode } from "react";
import { CircleCheck, ClipboardList, Hourglass, Users } from "lucide-react";
import { profileCard } from "@/components/profile/styles";
import SplitBar from "@/components/dashboard/SplitBar";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { applicantSummary, plural, RECENT_DAYS } from "@/lib/dashboardStats";
import type { ListingSummary, ListingWithApplicants } from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";
import { dataOf, type Loaded } from "@/lib/loaded";

type TileProps = {
  icon: ReactNode;
  label: string;
  // The route the tile counts from
  input: Loaded<unknown>;
  // undefined until the route has answered
  count: number | undefined;
  children: ReactNode;
};

function Tile({ icon, label, input, count, children }: TileProps) {
  function renderCount() {
    if (count !== undefined) {
      return (
        <>
          <p className="text-3xl font-semibold">{formatCount(count)}</p>
          <div className="mt-1 text-sm text-muted-foreground tabular-nums">{children}</div>
        </>
      );
    }
    if (input.state.status === "error") {
      return (
        <>
          <p className="text-base font-medium">
            Couldn’t load<span className="sr-only"> {label}</span>
          </p>
          <Button type="button" variant="outline" className="mt-2" onClick={input.retry}>
            Try Again<span className="sr-only">: {label}</span>
          </Button>
        </>
      );
    }
    return (
      <div aria-hidden="true">
        <Skeleton className="h-9 w-12" />
        <Skeleton className="mt-1 h-5 w-28" />
      </div>
    );
  }

  return (
    <div className={`${profileCard} col-span-3 min-w-0 p-5`}>
      <h2 className="flex items-center gap-2 text-sm text-muted-foreground [&>svg]:size-4 [&>svg]:shrink-0 [&>svg]:text-primary">
        {icon}
        {label}
      </h2>
      <div className="mt-2">{renderCount()}</div>
    </div>
  );
}

type SummaryTilesProps = {
  listings: Loaded<ListingSummary[]>;
  applications: Loaded<ListingWithApplicants[]>;
  today: Date;
};

export default function SummaryTiles({ listings, applications, today }: SummaryTilesProps) {
  const all = dataOf(listings);
  const open = all?.filter((listing) => listing.status === "open").length;
  const closed = (all?.length ?? 0) - (open ?? 0);

  const withApplicants = dataOf(applications);
  const summary = withApplicants && applicantSummary(withApplicants, today);
  const total = summary?.total ?? 0;
  const recent = summary?.recent ?? 0;
  const { submitted, accepted, rejected } = summary?.counts ?? { submitted: 0, accepted: 0, rejected: 0 };
  const decided = accepted + rejected;

  let closedText = closed > 0 ? plural(closed, "closed listing", "closed listings") : "No closed listings";
  if (all?.length === 0) closedText = "No listings yet";
  let recentText = `${recent > 0 ? formatCount(recent) : "None"} in the last ${RECENT_DAYS} days`;
  if (total === 0) recentText = "None yet";

  return (
    <div className="grid grid-cols-12 gap-5">
      <Tile icon={<ClipboardList aria-hidden="true" />} label="Open Listings" input={listings} count={open}>
        {closedText}
      </Tile>
      <Tile icon={<Users aria-hidden="true" />} label="Applicants" input={applications} count={summary?.total}>
        {recentText}
      </Tile>
      <Tile
        icon={<Hourglass aria-hidden="true" />}
        label="Awaiting Decision"
        input={applications}
        count={summary?.counts.submitted}
      >
        {submitted > 0
          ? `Across ${plural(summary?.awaitingListings ?? 0, "listing", "listings")}`
          : "Nothing to review"}
      </Tile>
      <Tile
        icon={<CircleCheck aria-hidden="true" />}
        label="Decisions Made"
        input={applications}
        count={summary && decided}
      >
        {decided > 0 ? (
          <>
            <SplitBar
              label={`${accepted} accepted, ${rejected} rejected`}
              parts={[
                { label: "Accepted", value: accepted, tone: "done" },
                { label: "Rejected", value: rejected, tone: "declined" },
              ]}
              className="mt-2 mb-2"
            />
            {formatCount(accepted)} accepted<span aria-hidden="true"> · </span>
            <span className="sr-only">, </span>
            {formatCount(rejected)} rejected
          </>
        ) : (
          "None yet"
        )}
      </Tile>
    </div>
  );
}

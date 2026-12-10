import { ChartColumn } from "lucide-react";
import { cn } from "cn";
import BigCount from "@/components/dashboard/BigCount";
import DashboardCard from "@/components/dashboard/DashboardCard";
import EmptyPanel from "@/components/dashboard/EmptyPanel";
import SectionWait from "@/components/dashboard/SectionWait";
import { Skeleton } from "@/components/ui/skeleton";
import { applicationsPerDay, axisTicks, CHART_DAYS, plural } from "@/lib/dashboardStats";
import { formatDayMonth } from "@/lib/formatDate";
import type { ListingWithApplicants } from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";
import { dataOf, type Loaded } from "@/lib/loaded";

type ApplicationsReceivedProps = {
  applications: Loaded<ListingWithApplicants[]>;
  today: Date;
};

// The days named on the x axis: the first, the middle and the last
const LABELLED_DAYS = [0, CHART_DAYS / 2, CHART_DAYS - 1];

function ChartSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-8 w-56" />
      <Skeleton className="h-40 w-full" />
    </div>
  );
}

function ColumnChart({ listings, today }: { listings: ListingWithApplicants[]; today: Date }) {
  const { days, total, peak, peakIndex } = applicationsPerDay(listings, today);
  const ticks = axisTicks(peak);
  const top = ticks[ticks.length - 1];
  const received = days
    .filter((day) => day.count > 0)
    .map((day) => `${formatDayMonth(day.date)}, ${formatCount(day.count)}`);
  const summary = `${plural(total, "application", "applications")} in the last ${CHART_DAYS} days`;

  return (
    <>
      <BigCount count={total}>
        {`${total === 1 ? "application" : "applications"} in the last ${CHART_DAYS} days`}
      </BigCount>

      <div
        role="img"
        aria-label={received.length > 0 ? `${summary}: ${received.join("; ")}.` : `${summary}.`}
        className="mt-8 mr-2 mb-7 ml-6"
      >
        <div className="relative h-30">
          {ticks.map((tick) => (
            <div
              key={tick}
              className={cn("absolute inset-x-0 border-t", tick === 0 && "border-chart-pending")}
              style={{ bottom: `${(tick / top) * 100}%` }}
            >
              <span className="absolute right-full -translate-y-1/2 pr-2 text-sm text-muted-foreground tabular-nums">
                {formatCount(tick)}
              </span>
            </div>
          ))}
          <div className="absolute inset-0 grid grid-cols-14">
            {days.map(({ date, count }, index) => (
              // The whole column takes the hover, so a day with none has a tooltip too
              <div
                key={date.getTime()}
                title={`${formatDayMonth(date)}: ${plural(count, "application", "applications")}`}
                className="relative flex items-end justify-center"
              >
                <div
                  className="relative w-3 rounded-t-sm bg-chart-done"
                  style={{ height: `${(count / top) * 100}%` }}
                >
                  {index === peakIndex && (
                    <span className="absolute bottom-full left-1/2 -translate-x-1/2 pb-0.5 text-sm font-semibold tabular-nums">
                      {formatCount(count)}
                    </span>
                  )}
                </div>
                {LABELLED_DAYS.includes(index) && (
                  <span className="absolute top-full left-1/2 -translate-x-1/2 pt-2 text-sm whitespace-nowrap text-muted-foreground">
                    {formatDayMonth(date)}
                  </span>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      <p className="mt-3 text-sm text-muted-foreground">
        {peakIndex === null
          ? `No applications in the last ${CHART_DAYS} days.`
          : `Most in one day: ${formatCount(peak)}, on ${formatDayMonth(days[peakIndex].date)}.`}
      </p>
    </>
  );
}

export default function ApplicationsReceived({ applications, today }: ApplicationsReceivedProps) {
  const listings = dataOf(applications);

  function renderContent() {
    if (!listings) {
      return <SectionWait name="applications received" inputs={[applications]} skeleton={<ChartSkeleton />} />;
    }
    if (listings.some((listing) => listing.applicants.length > 0)) {
      return <ColumnChart listings={listings} today={today} />;
    }
    return (
      <EmptyPanel title="No Applications Yet">
        {listings.length > 0
          ? "Daily applications show here once a listing receives one."
          : "Daily applications show here once your first listing receives one."}
      </EmptyPanel>
    );
  }

  return (
    <DashboardCard
      icon={<ChartColumn aria-hidden="true" />}
      title="Applications Received"
      description={`Per day across all your listings, last ${CHART_DAYS} days.`}
      className="col-span-5"
    >
      {renderContent()}
    </DashboardCard>
  );
}

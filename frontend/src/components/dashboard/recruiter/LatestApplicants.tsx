import { Users } from "lucide-react";
import ApplicantAvatar from "@/components/applicants/ApplicantAvatar";
import DashboardCard from "@/components/dashboard/DashboardCard";
import EmptyPanel from "@/components/dashboard/EmptyPanel";
import SectionWait from "@/components/dashboard/SectionWait";
import SplitBar from "@/components/dashboard/SplitBar";
import StatusBadge from "@/components/StatusBadge";
import { Skeleton } from "@/components/ui/skeleton";
import { latestApplicants, plural, type ListedApplicant } from "@/lib/dashboardStats";
import { formatDayMonth } from "@/lib/formatDate";
import type { ApplicationStatus, ListingWithApplicants, MatchScore } from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";
import { dataOf, type Loaded } from "@/lib/loaded";
import { STATUS, type Status } from "@/lib/status";

const APPLICANT_STATUS: Record<ApplicationStatus, Status> = {
  submitted: { ...STATUS.submitted, label: "Awaiting decision" },
  accepted: STATUS.accepted,
  rejected: STATUS.rejected,
};

function ApplicantsSkeleton() {
  return (
    <div className="space-y-6">
      {Array.from({ length: 5 }, (_, index) => (
        <Skeleton key={index} className="h-9 w-full" />
      ))}
    </div>
  );
}

function RequiredSkills({ match }: { match: MatchScore }) {
  const { evidenced_count: evidenced, required_count: required } = match;
  if (required === 0) return <p className="text-muted-foreground">No required skills</p>;

  return (
    <>
      <SplitBar
        label={`${evidenced} of ${plural(required, "required skill", "required skills")} evidenced`}
        parts={[
          { label: "Evidenced", value: evidenced, tone: "done" },
          { label: "Not evidenced", value: required - evidenced, tone: "pending" },
        ]}
      />
      <p aria-hidden="true" className="mt-1 text-muted-foreground tabular-nums">
        {formatCount(evidenced)} of {plural(required, "skill", "skills")}
      </p>
    </>
  );
}

function ApplicantLine({ applicant, listingTitle }: ListedApplicant) {
  return (
    <li className="grid grid-cols-[minmax(0,1fr)_6.5rem_9.75rem] items-center gap-3 py-3 text-sm first:pt-0 last:pb-0">
      <div className="flex min-w-0 items-center gap-3">
        <ApplicantAvatar name={applicant.candidate_name} />
        <div className="min-w-0">
          <p translate="no" title={applicant.candidate_name} className="truncate font-medium">
            {applicant.candidate_name}
          </p>
          <p className="flex text-muted-foreground">
            <span title={listingTitle} className="truncate">
              {listingTitle}
            </span>
            <span aria-hidden="true" className="whitespace-pre">
              {" · "}
            </span>
            <span className="sr-only">, applied </span>
            <time dateTime={applicant.applied_at} className="shrink-0 tabular-nums">
              {formatDayMonth(applicant.applied_at)}
            </time>
          </p>
        </div>
      </div>
      <div>
        <RequiredSkills match={applicant.match} />
      </div>
      <div className="flex justify-end">
        <StatusBadge {...APPLICANT_STATUS[applicant.status]} />
      </div>
    </li>
  );
}

export default function LatestApplicants({ applications }: { applications: Loaded<ListingWithApplicants[]> }) {
  const listings = dataOf(applications);
  const latest = listings && latestApplicants(listings);

  function renderContent() {
    if (!latest) {
      return <SectionWait name="your latest applicants" inputs={[applications]} skeleton={<ApplicantsSkeleton />} />;
    }
    if (latest.length === 0) {
      return (
        <EmptyPanel title="No Applicants Yet">
          New applicants show here with the required skills evidenced in their resume.
        </EmptyPanel>
      );
    }
    return (
      <ul className="divide-y">
        {latest.map(({ applicant, listingTitle }) => (
          <ApplicantLine key={applicant.application_id} applicant={applicant} listingTitle={listingTitle} />
        ))}
      </ul>
    );
  }

  return (
    <DashboardCard
      icon={<Users aria-hidden="true" />}
      title="Latest Applicants"
      description="Newest first, with the required skills evidenced in each submitted resume."
      action={latest && latest.length > 0 ? { label: "Review Applicants", to: "/recruiter/applications" } : undefined}
      className="col-span-7"
    >
      {renderContent()}
    </DashboardCard>
  );
}

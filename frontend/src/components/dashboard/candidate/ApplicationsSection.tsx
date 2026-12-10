import { Link } from "react-router";
import { Send } from "lucide-react";
import { cn } from "cn";
import BigCount from "@/components/dashboard/BigCount";
import { Swatch } from "@/components/dashboard/ChartLegend";
import type { ChartPart } from "@/components/dashboard/chartTones";
import DashboardCard from "@/components/dashboard/DashboardCard";
import EmptyPanel, { type Need } from "@/components/dashboard/EmptyPanel";
import SectionWait from "@/components/dashboard/SectionWait";
import SplitBar from "@/components/dashboard/SplitBar";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { latestAssessed } from "@/lib/candidateProgress";
import { countStatuses, latestDecision } from "@/lib/dashboardStats";
import { formatDate } from "@/lib/formatDate";
import type { CandidateApplication } from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";
import { dataOf, type Loaded } from "@/lib/loaded";
import type { CandidateProfile } from "@/lib/profileApi";
import type { ResumeSummary } from "@/lib/resumeApi";
import { APPLICATION_STATUS } from "@/lib/status";

type ApplicationsSectionProps = {
  profile: Loaded<CandidateProfile>;
  resumes: Loaded<ResumeSummary[]>;
  applications: Loaded<CandidateApplication[]>;
};

function ApplicationsSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-8 w-36" />
      <Skeleton className="h-2 w-full" />
      <Skeleton className="h-16 w-full" />
      <Skeleton className="h-24 w-full" />
    </div>
  );
}

function LatestDecision({ applications }: { applications: CandidateApplication[] }) {
  const latest = latestDecision(applications);

  if (!latest) return <p className="mt-5 text-sm text-muted-foreground">No decisions yet.</p>;

  const { icon: Icon, label } = APPLICATION_STATUS[latest.status];
  return (
    <div className="mt-5 rounded-lg bg-background p-3 text-sm">
      <h3 className="font-semibold text-muted-foreground">Latest Decision</h3>
      <p className="mt-1.5 flex items-center gap-1.5 text-muted-foreground">
        <span
          className={cn(
            "inline-flex items-center gap-1.5 font-medium",
            latest.status === "accepted" ? "text-emerald-800" : "text-zinc-800",
          )}
        >
          <Icon aria-hidden="true" className="size-4 shrink-0" />
          {label}
        </span>
        <span aria-hidden="true">·</span>
        <time dateTime={latest.decided_at} className="tabular-nums">
          {formatDate(latest.decided_at)}
        </time>
      </p>
      <p className="mt-1.5 text-zinc-700 wrap-anywhere">
        {latest.title}, <span translate="no">{latest.company_name}</span>
      </p>
    </div>
  );
}

function StatusChart({ applications }: { applications: CandidateApplication[] }) {
  const counts = countStatuses(applications);
  const parts: ChartPart[] = [
    { label: APPLICATION_STATUS.submitted.label, value: counts.submitted, tone: "pending" },
    { label: APPLICATION_STATUS.accepted.label, value: counts.accepted, tone: "done" },
    { label: APPLICATION_STATUS.rejected.label, value: counts.rejected, tone: "declined" },
  ];

  return (
    <>
      <BigCount count={applications.length}>{applications.length === 1 ? "application" : "applications"}</BigCount>
      <SplitBar
        label={`${counts.submitted} submitted, ${counts.accepted} accepted, ${counts.rejected} not selected`}
        parts={parts}
        className="mt-3"
      />
      <ul className="mt-4 space-y-1">
        {parts.map(({ label, value, tone }) => (
          <li key={label} className="flex items-center gap-2 text-sm">
            <Swatch tone={tone} />
            <span className="flex-1">{label}</span>
            <span className="font-semibold tabular-nums">{formatCount(value)}</span>
          </li>
        ))}
      </ul>
      <LatestDecision applications={applications} />
    </>
  );
}

export default function ApplicationsSection({ profile, resumes, applications }: ApplicationsSectionProps) {
  const sent = dataOf(applications);

  function renderContent() {
    if (!sent) {
      return <SectionWait name="your applications" inputs={[applications]} skeleton={<ApplicationsSkeleton />} />;
    }
    if (sent.length > 0) return <StatusChart applications={sent} />;

    const account = dataOf(profile);
    const resumeList = dataOf(resumes);
    // Left out until both are known, or if either fails, rather than guess
    let needs: Need[] = [];
    if (account && resumeList) {
      needs = [
        { label: "Target role", met: account.target_role !== null, to: "/candidate/profile" },
        { label: "Assessed resume", met: latestAssessed(resumeList) !== null, to: "/candidate/resume" },
      ];
    }
    const canApply = needs.length > 0 && needs.every((need) => need.met);
    return (
      <EmptyPanel
        title="No Applications Yet"
        needs={canApply ? [] : needs}
        action={
          canApply && (
            <Button asChild variant="outline">
              <Link to="/candidate/jobs">Browse Jobs</Link>
            </Button>
          )
        }
      >
        Apply to open listings with your latest assessed resume.
      </EmptyPanel>
    );
  }

  return (
    <DashboardCard
      icon={<Send aria-hidden="true" />}
      title="Applications"
      description="Where each of your applications stands."
      action={sent && sent.length > 0 ? { label: "View Applications", to: "/candidate/applications" } : undefined}
      className="col-span-4"
    >
      {renderContent()}
    </DashboardCard>
  );
}

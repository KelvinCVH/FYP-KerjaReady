import { Fragment } from "react";
import { Link } from "react-router";
import { FileText } from "lucide-react";
import DashboardCard from "@/components/dashboard/DashboardCard";
import EmptyPanel from "@/components/dashboard/EmptyPanel";
import SectionWait from "@/components/dashboard/SectionWait";
import SegmentedMeter from "@/components/dashboard/SegmentedMeter";
import StatusBadge from "@/components/StatusBadge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { formatDate } from "@/lib/formatDate";
import { dataOf, type Loaded } from "@/lib/loaded";
import { hasResults, isFinalStatus, type ResumeAssessment, type ResumeRatings } from "@/lib/resumeApi";
import { RUBRIC, RUBRIC_SECTIONS } from "@/lib/rubric";
import { ASSESSMENT_STATUS } from "@/lib/status";

const RESUME = "/candidate/resume";
const TOP_LEVEL = 3;

function ResumeFile({ name, assessedAt }: { name: string; assessedAt?: string }) {
  return (
    <div className="flex items-center gap-3 rounded-lg bg-background px-3 py-2.5">
      <FileText aria-hidden="true" className="size-4 shrink-0 text-muted-foreground" />
      <div className="min-w-0">
        <p translate="no" title={name} className="truncate text-sm font-medium">
          {name}
        </p>
        {assessedAt && (
          <p className="text-sm text-muted-foreground tabular-nums">
            Assessed <time dateTime={assessedAt}>{formatDate(assessedAt)}</time>
          </p>
        )}
      </div>
    </div>
  );
}

function Ratings({ ratings }: { ratings: ResumeRatings }) {
  return (
    <>
      <div className="mt-5 grid grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-3">
        {RUBRIC_SECTIONS.map((section) => (
          <Fragment key={section.key}>
            <h3 className="col-span-3 text-sm font-semibold text-muted-foreground not-first:mt-2">{section.title}</h3>
            {RUBRIC.filter((criterion) => criterion.section === section.key).map(({ key, name, levels }) => {
              const level = ratings[key];
              const { label } = levels[level];
              return (
                <Fragment key={key}>
                  <p className="text-sm whitespace-nowrap">{name}</p>
                  <SegmentedMeter
                    label={`${name}: ${label}, ${level} of ${TOP_LEVEL} steps`}
                    filled={level}
                    total={TOP_LEVEL}
                  />
                  <p className="text-right text-sm whitespace-nowrap text-muted-foreground">{label}</p>
                </Fragment>
              );
            })}
          </Fragment>
        ))}
      </div>
      <p className="mt-auto pt-5 text-sm text-muted-foreground">No overall score: each criterion stands alone.</p>
    </>
  );
}

function ResumeSkeleton() {
  return (
    <div className="space-y-5">
      <Skeleton className="h-15 w-full" />
      {Array.from({ length: 4 }, (_, index) => (
        <Skeleton key={index} className="h-4 w-full" />
      ))}
    </div>
  );
}

export default function ResumeSection({ latest }: { latest: Loaded<ResumeAssessment | null> }) {
  const resume = dataOf(latest);
  let action: { label: string; to: string } | undefined;
  let content;

  if (resume === undefined) {
    content = <SectionWait name="your resume assessment" inputs={[latest]} skeleton={<ResumeSkeleton />} />;
  } else if (resume === null) {
    content = (
      <EmptyPanel
        title="No Resume Yet"
        action={
          <Button asChild>
            <Link to={RESUME}>Upload Resume</Link>
          </Button>
        }
      >
        Upload your resume as a PDF to see how it rates on work evidence, outcomes, skills in use and language.
      </EmptyPanel>
    );
  } else if (hasResults(resume)) {
    action = { label: "View Ratings", to: RESUME };
    content = (
      <>
        <ResumeFile name={resume.file_name} assessedAt={resume.ratings.rated_at} />
        <Ratings ratings={resume.ratings} />
      </>
    );
  } else {
    action = { label: "View Assessment", to: RESUME };
    // A finished assessment without ratings to show is one that failed
    const status = resume.status === "done" ? "failed" : resume.status;
    content = (
      <>
        <ResumeFile name={resume.file_name} />
        <div className="mt-4">
          <StatusBadge {...ASSESSMENT_STATUS[status]} />
        </div>
        <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
          {isFinalStatus(status)
            ? "The assessment did not finish. Open it to see what to do."
            : "Your resume is being assessed. Open it to see its progress."}
        </p>
      </>
    );
  }

  return (
    <DashboardCard
      icon={<FileText aria-hidden="true" />}
      title="Resume Assessment"
      description="How your latest resume rates on each criterion."
      action={action}
      className="col-span-5"
    >
      {content}
    </DashboardCard>
  );
}

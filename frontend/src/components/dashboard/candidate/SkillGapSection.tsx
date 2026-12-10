import { ChartBar, CircleCheck, CircleDashed } from "lucide-react";
import { cn } from "cn";
import BigCount from "@/components/dashboard/BigCount";
import ChartLegend from "@/components/dashboard/ChartLegend";
import DashboardCard from "@/components/dashboard/DashboardCard";
import EmptyPanel from "@/components/dashboard/EmptyPanel";
import SectionWait from "@/components/dashboard/SectionWait";
import SplitBar from "@/components/dashboard/SplitBar";
import { Skeleton } from "@/components/ui/skeleton";
import { latestAssessed } from "@/lib/candidateProgress";
import { plural, topSkills, type TopSkill } from "@/lib/dashboardStats";
import { formatCalendarDate } from "@/lib/formatDate";
import { dataOf, type Loaded } from "@/lib/loaded";
import type { CandidateProfile } from "@/lib/profileApi";
import { isFinalStatus, type ResumeSummary } from "@/lib/resumeApi";
import type { SkillGap, SkillGapRole } from "@/lib/skillGapApi";

type SkillGapSectionProps = {
  profile: Loaded<CandidateProfile>;
  resumes: Loaded<ResumeSummary[]>;
  // Stays loading until there is an assessed resume to compare
  skillGap: Loaded<SkillGap>;
};

function SkillGapSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-8 w-72" />
      <Skeleton className="h-2 w-full" />
      {Array.from({ length: 8 }, (_, index) => (
        <Skeleton key={index} className="h-4 w-full" />
      ))}
    </div>
  );
}

// One image to screen readers, whose label says every bar
function SkillBars({ skills, postings }: { skills: TopSkill[]; postings: string }) {
  const largest = skills[0].share;
  const summary = skills
    .map(({ name, percent, evidenced }) => `${name} ${percent}%, ${evidenced ? "evidenced" : "not evidenced"}`)
    .join("; ");

  return (
    <div
      role="img"
      aria-label={`The ${skills.length} skills in the most postings, out of ${postings}: ${summary}.`}
      className="mt-2"
    >
      {skills.map(({ id, name, share, percent, evidenced }) => {
        const Icon = evidenced ? CircleCheck : CircleDashed;
        return (
          <div key={id} className="grid grid-cols-[9rem_minmax(0,1fr)_2.75rem] items-center">
            <p className="flex min-w-0 items-center gap-1.5 pr-2 text-sm">
              <Icon
                aria-hidden="true"
                className={cn("size-4 shrink-0", evidenced ? "text-chart-done" : "text-muted-foreground")}
              />
              <span translate="no" title={name} className="truncate">
                {name}
              </span>
            </p>
            <div className="flex h-8 items-center border-l border-chart-pending">
              <div
                title={`${name}: in ${percent}% of postings, ${evidenced ? "evidenced" : "not evidenced"} in your resume`}
                className={cn("h-3 rounded-r-sm", evidenced ? "bg-chart-done" : "bg-chart-pending")}
                style={{ width: `${largest > 0 ? (share / largest) * 100 : 0}%` }}
              />
            </div>
            <p className="text-right text-sm text-muted-foreground tabular-nums">{percent}%</p>
          </div>
        );
      })}
    </div>
  );
}

function Chart({ gap, role, fileName }: { gap: SkillGap; role: SkillGapRole; fileName: string }) {
  const evidenced = gap.evidenced.length;
  const notEvidenced = gap.not_evidenced.length;
  const skills = topSkills(gap);

  return (
    <>
      <BigCount count={evidenced} total={evidenced + notEvidenced}>
        {`${role.title} skills evidenced in your resume`}
      </BigCount>
      <SplitBar
        label={`${plural(evidenced, "skill", "skills")} evidenced in your resume, ${notEvidenced} not evidenced`}
        parts={[
          { label: "Evidenced", value: evidenced, tone: "done" },
          { label: "Not evidenced", value: notEvidenced, tone: "pending" },
        ]}
        className="mt-3"
      />
      <div className="mt-6 flex flex-wrap items-center justify-between gap-x-4 gap-y-1">
        <h3 className="text-sm font-semibold tabular-nums">
          Top {skills.length} {skills.length === 1 ? "Skill" : "Skills"} in{" "}
          {plural(role.posting_count, "Posting", "Postings")}
        </h3>
        <ChartLegend
          items={[
            { label: "Evidenced", tone: "done" },
            { label: "Not evidenced", tone: "pending" },
          ]}
        />
      </div>
      <SkillBars skills={skills} postings={plural(role.posting_count, "posting", "postings")} />
      <p className="mt-3 text-sm text-muted-foreground wrap-anywhere">
        {role.first_posted && role.last_posted && (
          <>
            Postings from <time dateTime={role.first_posted}>{formatCalendarDate(role.first_posted)}</time> to{" "}
            <time dateTime={role.last_posted}>{formatCalendarDate(role.last_posted)}</time>
            <span aria-hidden="true"> · </span>
            <span className="sr-only">. </span>
          </>
        )}
        Based on <span translate="no">{fileName}</span>
      </p>
    </>
  );
}

// Compares the newest assessed resume, as the Skill Gap page does when it opens
export default function SkillGapSection({ profile, resumes, skillGap }: SkillGapSectionProps) {
  const account = dataOf(profile);
  const resumeList = dataOf(resumes);
  const gap = dataOf(skillGap);
  const roleTitle = gap ? gap.target_role?.title : account?.target_role?.title;
  const hasChart = gap?.target_role != null && gap.evidenced.length + gap.not_evidenced.length > 0;

  function renderContent() {
    const wait = (input: Loaded<unknown>) => (
      <SectionWait name="your skill gap" inputs={[input]} skeleton={<SkillGapSkeleton />} />
    );
    if (!resumeList) return wait(resumes);

    const assessed = latestAssessed(resumeList);
    // Without an assessed resume there is no skill gap, so the chip for the role comes from the profile
    if (!assessed && !account) return wait(profile);
    if (assessed && !gap) return wait(skillGap);

    const role = gap?.target_role;
    if (!assessed || !gap || !role) {
      const assessing = !assessed && resumeList.length > 0 && !isFinalStatus(resumeList[0].status);
      return (
        <EmptyPanel
          title="Not Available Yet"
          needs={[
            { label: "Target role", met: !assessed && account?.target_role != null, to: "/candidate/profile" },
            { label: "Assessed resume", met: assessed !== null, to: "/candidate/resume" },
          ]}
        >
          Compare the skills in your resume with the skills employers ask for in your target role.
          {assessing && " Your resume is still being assessed."}
        </EmptyPanel>
      );
    }
    if (!hasChart) {
      return (
        <EmptyPanel title="No Skills to Show Yet">
          There isn’t enough job posting data to list skills for {role.title} yet.
        </EmptyPanel>
      );
    }
    return <Chart gap={gap} role={role} fileName={assessed.file_name} />;
  }

  return (
    <DashboardCard
      icon={<ChartBar aria-hidden="true" />}
      title="Skill Gap"
      description={`Skills employers ask for in ${roleTitle ? `${roleTitle} postings` : "your target role"}, compared with your resume.`}
      action={hasChart ? { label: "View Skill Gap", to: "/candidate/skill-gap" } : undefined}
      className="col-span-7"
    >
      {renderContent()}
    </DashboardCard>
  );
}

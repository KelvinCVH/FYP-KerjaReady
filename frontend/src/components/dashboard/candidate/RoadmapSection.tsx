import { Circle, CircleCheck, Map as MapIcon } from "lucide-react";
import { cn } from "cn";
import BigCount from "@/components/dashboard/BigCount";
import DashboardCard from "@/components/dashboard/DashboardCard";
import EmptyPanel from "@/components/dashboard/EmptyPanel";
import SectionWait from "@/components/dashboard/SectionWait";
import SegmentedMeter from "@/components/dashboard/SegmentedMeter";
import { Skeleton } from "@/components/ui/skeleton";
import { roadmapProgress } from "@/lib/dashboardStats";
import { dataOf, type Loaded } from "@/lib/loaded";
import type { Roadmap, RoadmapResponse } from "@/lib/roadmapApi";
import { postingPercent } from "@/lib/roadmapText";

const WHAT_IT_IS = "Get six skills to work on, each with learning objectives and a practice project.";

function RoadmapSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-8 w-40" />
      <Skeleton className="h-2 w-full" />
      {Array.from({ length: 6 }, (_, index) => (
        <Skeleton key={index} className="h-5 w-full" />
      ))}
    </div>
  );
}

function SkillList({ roadmap, roleTitle }: { roadmap: Roadmap; roleTitle: string }) {
  const { done, total, next } = roadmapProgress(roadmap);

  return (
    <>
      <BigCount count={done} total={total}>
        {total === 1 ? "skill marked done" : "skills marked done"}
      </BigCount>
      <div className="mt-3">
        <SegmentedMeter label={`${done} of ${total} skills marked done`} filled={done} total={total} />
      </div>
      <ul className="-mx-2 mt-4 space-y-0.5">
        {roadmap.skill_milestones.map((milestone) => {
          const { skill, done: isDone } = milestone;
          const isNext = milestone === next;
          const Icon = isDone ? CircleCheck : Circle;
          return (
            <li
              key={skill}
              className={cn("flex min-h-9 items-center gap-2 rounded-lg px-2 text-sm", isNext && "bg-primary-subtle")}
            >
              <Icon
                aria-hidden="true"
                className={cn("size-4 shrink-0", isDone ? "text-chart-done" : "text-muted-foreground")}
              />
              <span title={skill} className={cn("min-w-0 flex-1 truncate", isDone && "text-muted-foreground")}>
                <span translate="no">{skill}</span>
                <span className="sr-only">, {isDone ? "done" : "not done"}, </span>
              </span>
              {isNext && (
                <span className="rounded-lg border bg-card px-2 text-sm font-medium text-primary">Next</span>
              )}
              <span className="text-muted-foreground tabular-nums">
                {postingPercent(milestone.postings, milestone.role_postings)}%
                <span className="sr-only"> of postings</span>
              </span>
            </li>
          );
        })}
      </ul>
      <p className="mt-auto pt-5 text-sm leading-relaxed text-muted-foreground">
        Percent: share of {roleTitle} postings that ask for the skill. A skill shows as evidenced in your skill gap only
        once it is in your resume.
      </p>
    </>
  );
}

export default function RoadmapSection({ roadmap }: { roadmap: Loaded<RoadmapResponse> }) {
  const data = dataOf(roadmap);

  function renderContent() {
    if (!data) return <SectionWait name="your learning roadmap" inputs={[roadmap]} skeleton={<RoadmapSkeleton />} />;

    const { resume, target_role: role, run, roadmap: written } = data;
    if (!resume || !role) {
      return (
        <EmptyPanel
          title="Not Available Yet"
          needs={[
            { label: "Target role", met: role !== null, to: "/candidate/profile" },
            { label: "Assessed resume", met: resume !== null, to: "/candidate/resume" },
          ]}
        >
          {WHAT_IT_IS}
        </EmptyPanel>
      );
    }
    if (written && written.skill_milestones.length > 0) return <SkillList roadmap={written} roleTitle={role.title} />;
    if (written) {
      return (
        <EmptyPanel title="No Skills Left to Build">
          Your resume evidences every skill in this role’s profile.
        </EmptyPanel>
      );
    }
    if (!run) return <EmptyPanel title="No Roadmap Yet">{WHAT_IT_IS}</EmptyPanel>;
    if (run.status === "running") {
      return (
        <EmptyPanel title="Being Written">Your roadmap is being written. Open it to see its progress.</EmptyPanel>
      );
    }
    return <EmptyPanel title="Could Not Be Written">Open your roadmap to try writing it again.</EmptyPanel>;
  }

  return (
    <DashboardCard
      icon={<MapIcon aria-hidden="true" />}
      title="Learning Roadmap"
      description="Six skills to work on, chosen from your skill gap."
      action={data?.resume && data.target_role ? { label: "Open Roadmap", to: "/candidate/roadmap" } : undefined}
      className="col-span-4"
    >
      {renderContent()}
    </DashboardCard>
  );
}

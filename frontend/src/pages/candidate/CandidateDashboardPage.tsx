import { useState } from "react";
import ApplicationsSection from "@/components/dashboard/candidate/ApplicationsSection";
import JobsSection from "@/components/dashboard/candidate/JobsSection";
import ProgressCard from "@/components/dashboard/candidate/ProgressCard";
import ResumeSection from "@/components/dashboard/candidate/ResumeSection";
import RoadmapSection from "@/components/dashboard/candidate/RoadmapSection";
import SkillGapSection from "@/components/dashboard/candidate/SkillGapSection";
import TargetRoleBox from "@/components/dashboard/candidate/TargetRoleBox";
import { useApiData, type ApiDataState } from "@/hooks/useApiData";
import { usePageTitle } from "@/hooks/usePageTitle";
import { useSkillGap } from "@/hooks/useSkillGap";
import { candidateProgress, latestAssessed } from "@/lib/candidateProgress";
import { getApplications, getOpenListings } from "@/lib/listingApi";
import { dataOf, loadingAnnouncement, retryFailed, type Loaded } from "@/lib/loaded";
import { getCandidateProfile, type CandidateProfile } from "@/lib/profileApi";
import { getLatestResume, listResumes } from "@/lib/resumeApi";
import { getRoadmap } from "@/lib/roadmapApi";

// Every open listing. The Jobs section keeps the target role's, so this needn't wait for the profile.
function getAllOpenListings() {
  return getOpenListings({ roleId: null, location: null, match: false });
}

function subtitle(profile: ApiDataState<CandidateProfile>) {
  if (profile.status !== "ready") return "Your progress, and what to do next.";
  const role = profile.data.target_role;
  if (!role) return "Start here. Each step unlocks the next part of KerjaReady.";
  return `Your progress towards ${role.title} roles, and what to do next.`;
}

// Everything a candidate can do, where they stand in it and what to do next (KR-240). Read-only: it never starts
// anything or checks again by itself, so it doesn't use useRoadmap or useAssessmentStatus, which do.
export default function CandidateDashboardPage() {
  usePageTitle("Dashboard | KerjaReady");

  // Read once, so every count of days ends on the same one
  const [today] = useState(() => new Date());
  const profile = useApiData(getCandidateProfile);
  const latest = useApiData(getLatestResume);
  const resumes = useApiData(listResumes);
  const roadmap = useApiData(getRoadmap);
  const listings = useApiData(getAllOpenListings);
  const applications = useApiData(getApplications);

  // The resume the Skill Gap page opens with: the newest assessed one
  const gap = useSkillGap(latestAssessed(dataOf(resumes) ?? [])?.resume_id ?? null);
  const skillGap = {
    state: gap.state.status === "idle" ? { status: "loading" as const } : gap.state,
    retry: gap.retry,
  };

  const routes: Loaded<unknown>[] = [profile, latest, resumes, roadmap, listings, applications];
  // Without an assessed resume the skill gap stays loading, but nothing is on its way
  if (gap.state.status !== "idle") routes.push(skillGap);
  const announcement = loadingAnnouncement(routes);
  const progress = candidateProgress({
    profile: profile.state,
    latest: latest.state,
    resumes: resumes.state,
    skillGap: skillGap.state,
    roadmap: roadmap.state,
    applications: applications.state,
  });

  return (
    <div className="max-w-5xl">
      <div className="flex items-start justify-between gap-8">
        <div className="min-w-0">
          <h1 className="text-2xl font-semibold text-balance">Dashboard</h1>
          <p className="mt-2 text-base leading-relaxed text-muted-foreground">{subtitle(profile.state)}</p>
        </div>
        <TargetRoleBox profile={profile} />
      </div>
      <p role="status" className="sr-only">
        {announcement}
      </p>
      <div className="mt-6 space-y-5">
        <ProgressCard
          progress={progress}
          onRetry={() => retryFailed([profile, latest, resumes, skillGap, roadmap, applications])}
        />
        <div className="grid grid-cols-12 gap-5">
          <ResumeSection latest={latest} />
          <SkillGapSection profile={profile} resumes={resumes} skillGap={skillGap} />
          <RoadmapSection roadmap={roadmap} />
          <JobsSection profile={profile} listings={listings} today={today} />
          <ApplicationsSection profile={profile} resumes={resumes} applications={applications} />
        </div>
      </div>
    </div>
  );
}

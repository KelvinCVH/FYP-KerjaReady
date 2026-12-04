import { useCallback, useId } from "react";
import { CircleSlash } from "lucide-react";
import ProfileLoadError from "@/components/profile/ProfileLoadError";
import { Button } from "@/components/ui/button";
import { useApiData } from "@/hooks/useApiData";
import { formatDate } from "@/lib/formatDate";
import { getOpenListing, type Application } from "@/lib/listingApi";
import { employmentTypeLabel } from "@/lib/listingOptions";
import ApplyAction from "./ApplyAction";
import CompanyTile from "./CompanyTile";
import JobsMessagePanel from "./JobsMessagePanel";
import { JobDetailSkeleton } from "./JobsSkeleton";
import MatchScoreSummary from "./MatchScoreSummary";
import RequiredSkills from "./RequiredSkills";
import UploadResumeNotice from "./UploadResumeNotice";

const LOAD_FAILED = "We couldn’t load this job. Try again.";

type JobDetailProps = {
  listingId: string;
  match: boolean;
  onShowMatchScores: () => void;
  onApplied: (listingId: number, application: Application) => void;
  onStale: () => void;
};

export function JobUnavailable() {
  return (
    <JobsMessagePanel icon={<CircleSlash aria-hidden="true" />} tone="neutral" title="This listing is no longer available">
      The recruiter may have closed it. Choose another job from the list.
    </JobsMessagePanel>
  );
}

function ShowMatchScoresPrompt({ onShow }: { onShow: () => void }) {
  return (
    <div className="mt-5 flex flex-wrap items-center gap-x-4 gap-y-3 rounded-xl bg-background px-4 py-3">
      <p className="min-w-0 flex-1 text-sm text-muted-foreground">
        Show match scores to see which of this job’s required skills your resume evidences.
      </p>
      <Button type="button" variant="outline" onClick={onShow}>
        Show Match Scores
      </Button>
    </div>
  );
}

export default function JobDetail({ listingId, match, onShowMatchScores, onApplied, onStale }: JobDetailProps) {
  const headingId = useId();
  const load = useCallback(() => getOpenListing(listingId, match), [listingId, match]);
  const { state, retry, setData } = useApiData(load);

  if (state.status === "loading") return <JobDetailSkeleton />;

  if (state.status === "error") {
    if (state.httpStatus === 404) return <JobUnavailable />;
    return (
      <ProfileLoadError
        status={state.httpStatus}
        message={state.httpStatus === 503 ? state.message : LOAD_FAILED}
        onRetry={retry}
      />
    );
  }

  const { listing, resume } = state.data;

  function markApplied(application: Application) {
    setData((data) => ({ ...data, listing: { ...data.listing, application } }));
    onApplied(listing.listing_id, application);
  }

  function reloadAfterStale() {
    retry();
    onStale();
  }

  const facts = [
    { term: "Role", detail: listing.role_title },
    { term: "Location", detail: listing.location },
    { term: "Employment Type", detail: employmentTypeLabel(listing.employment_type) },
    {
      term: "Posted",
      detail: (
        <time dateTime={listing.posted_at} className="tabular-nums">
          {formatDate(listing.posted_at)}
        </time>
      ),
    },
  ];

  return (
    <section
      aria-labelledby={headingId}
      tabIndex={0}
      className="max-h-[calc(100dvh-4rem)] overflow-y-auto overscroll-contain rounded-xl border bg-card p-6 outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex min-w-0 items-center gap-4">
          <CompanyTile company={listing.company_name} size="lg" />
          <div className="min-w-0">
            <h2 id={headingId} className="text-xl font-semibold text-balance break-words">
              {listing.title}
            </h2>
            <p translate="no" className="mt-0.5 text-base break-words text-muted-foreground">
              {listing.company_name}
            </p>
          </div>
        </div>
        <ApplyAction listing={listing} resume={resume} onApplied={markApplied} onStale={reloadAfterStale} />
      </div>

      <dl className="mt-5 grid grid-cols-2 gap-x-6 gap-y-4 border-y py-5">
        {facts.map(({ term, detail }) => (
          <div key={term} className="min-w-0">
            <dt className="text-sm text-muted-foreground">{term}</dt>
            <dd className="mt-0.5 text-base break-words">{detail}</dd>
          </div>
        ))}
      </dl>

      {resume === null ? (
        <div className="mt-5">
          <UploadResumeNotice inset>Upload your resume to see your match score for this job.</UploadResumeNotice>
        </div>
      ) : listing.match ? (
        <MatchScoreSummary match={listing.match} resume={resume} />
      ) : (
        <ShowMatchScoresPrompt onShow={onShowMatchScores} />
      )}

      <RequiredSkills
        skills={listing.skills}
        evidenced={listing.match ? listing.evidenced_skills : undefined}
        notEvidenced={listing.match ? listing.not_evidenced_skills : undefined}
      />

      <div className="mt-6">
        <h3 className="text-base font-semibold">Job Description</h3>
        <p className="mt-2 max-w-[65ch] text-base leading-relaxed break-words whitespace-pre-line">
          {listing.description}
        </p>
      </div>
    </section>
  );
}

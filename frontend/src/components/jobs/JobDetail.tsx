import { useCallback, useId } from "react";
import { CircleSlash } from "lucide-react";
import ProfileLoadError from "@/components/profile/ProfileLoadError";
import { useApiData } from "@/hooks/useApiData";
import { formatDate } from "@/lib/formatDate";
import { getOpenListing } from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";
import { employmentTypeLabel } from "@/lib/listingOptions";
import CompanyTile from "./CompanyTile";
import JobsMessagePanel from "./JobsMessagePanel";
import { JobDetailSkeleton } from "./JobsSkeleton";

const LOAD_FAILED = "We couldn’t load this job. Try again.";
const countChip = "rounded-lg bg-muted px-2 py-0.5 text-sm font-medium text-muted-foreground tabular-nums";

export function JobUnavailable() {
  return (
    <JobsMessagePanel icon={<CircleSlash aria-hidden="true" />} tone="neutral" title="This listing is no longer available">
      The recruiter may have closed it. Choose another job from the list.
    </JobsMessagePanel>
  );
}

export default function JobDetail({ listingId }: { listingId: string }) {
  const headingId = useId();
  const load = useCallback(() => getOpenListing(listingId), [listingId]);
  const { state, retry } = useApiData(load);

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

  const listing = state.data;
  const skillCount = listing.skills.length;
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
      <div className="flex items-center gap-4">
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

      <dl className="mt-5 grid grid-cols-2 gap-x-6 gap-y-4 border-y py-5">
        {facts.map(({ term, detail }) => (
          <div key={term} className="min-w-0">
            <dt className="text-sm text-muted-foreground">{term}</dt>
            <dd className="mt-0.5 text-base break-words">{detail}</dd>
          </div>
        ))}
      </dl>

      <div className="mt-5">
        <div className="flex items-center gap-2">
          <h3 className="text-base font-semibold">Required Skills</h3>
          <span aria-hidden="true" className={countChip}>
            {formatCount(skillCount)}
          </span>
        </div>
        {skillCount > 0 && (
          <ul
            aria-label={`${skillCount} required ${skillCount === 1 ? "skill" : "skills"}`}
            className="mt-3 flex flex-wrap gap-2"
          >
            {listing.skills.map((skill) => (
              <li key={skill} translate="no" className="rounded-lg bg-muted px-2.5 py-1 text-sm">
                {skill}
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="mt-6">
        <h3 className="text-base font-semibold">Job Description</h3>
        <p className="mt-2 max-w-[65ch] text-base leading-relaxed break-words whitespace-pre-line">
          {listing.description}
        </p>
      </div>
    </section>
  );
}

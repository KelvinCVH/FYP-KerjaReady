import { useCallback, useRef, type ReactNode } from "react";
import { useLocation, useParams, useSearchParams } from "react-router";
import { Briefcase, Search, X } from "lucide-react";
import JobCard from "@/components/jobs/JobCard";
import JobDetail, { JobUnavailable } from "@/components/jobs/JobDetail";
import JobFilters from "@/components/jobs/JobFilters";
import JobsMessagePanel from "@/components/jobs/JobsMessagePanel";
import { JobDetailSkeleton, JobFiltersSkeleton, JobListSkeleton } from "@/components/jobs/JobsSkeleton";
import TargetRoleBanner from "@/components/jobs/TargetRoleBanner";
import ProfileLoadError from "@/components/profile/ProfileLoadError";
import { Button } from "@/components/ui/button";
import { useApiData } from "@/hooks/useApiData";
import { useKeyedApiData } from "@/hooks/useKeyedApiData";
import { usePageTitle } from "@/hooks/usePageTitle";
import { ALL, readLocationParam, readRoleParam, resolveRole, resultsText } from "@/lib/jobFilters";
import { getOpenListings, isListingId } from "@/lib/listingApi";
import { getCandidateProfile, getRoles } from "@/lib/profileApi";

const LOAD_FAILED = "We couldn’t load the jobs. Try again.";

function JobColumns({ list, detail }: { list: ReactNode; detail: ReactNode }) {
  return (
    <div className="grid grid-cols-[20rem_minmax(0,1fr)] items-start gap-5">
      <div className="min-w-0">{list}</div>
      <div className="sticky top-8 min-w-0">{detail}</div>
    </div>
  );
}

export default function JobsPage() {
  usePageTitle("Jobs | KerjaReady");

  const { listingId } = useParams();
  const { search } = useLocation();
  const [searchParams, setSearchParams] = useSearchParams();
  const { state: profile, retry: retryProfile } = useApiData(getCandidateProfile);
  const { state: roles, retry: retryRoles } = useApiData(getRoles);
  const roleTrigger = useRef<HTMLButtonElement>(null);

  const roleList = roles.status === "ready" ? roles.data : null;
  const targetRoleId = profile.status === "ready" ? (profile.data.target_role?.role_id ?? null) : undefined;
  const location = readLocationParam(searchParams.get("location"));
  const role = resolveRole(readRoleParam(searchParams.get("role")), roleList, targetRoleId);

  const listingsKey = role === undefined ? null : `${role}|${location ?? ""}`;
  const loadListings = useCallback(
    () => getOpenListings({ roleId: typeof role === "number" ? role : null, location }),
    [role, location],
  );
  const { state: listings, retry: retryListings } = useKeyedApiData(listingsKey, loadListings);

  const pageError =
    roles.status === "error" ? roles : role === undefined && profile.status === "error" ? profile : null;
  const results = listings.status === "ready" ? listings.data : null;
  const roleTitle = typeof role === "number" ? (roleList?.find((item) => item.role_id === role)?.title ?? null) : null;
  const filtered = role !== ALL || location !== null;

  let status = "";
  if (!pageError && listings.status !== "error") {
    status = results && roleList ? resultsText(results.length, roleTitle, location) : "Loading jobs…";
  }

  const urlId = listingId ?? null;
  const shownId = urlId ?? (results && results.length > 0 ? String(results[0].listing_id) : null);

  function retryPage() {
    if (roles.status === "error") retryRoles();
    if (profile.status === "error") retryProfile();
  }

  function setParam(name: string, value: string | null) {
    setSearchParams((current) => {
      const next = new URLSearchParams(current);
      if (value === null) next.delete(name);
      else next.set(name, value);
      return next;
    });
  }

  function clearFilters() {
    setSearchParams({ role: ALL });
    roleTrigger.current?.focus();
  }

  function renderDetail() {
    if (shownId === null) return null;
    if (!isListingId(shownId)) return <JobUnavailable />;
    return <JobDetail key={shownId} listingId={shownId} />;
  }

  function renderContent() {
    if (pageError) return null;

    if (listings.status === "error") {
      return (
        <ProfileLoadError
          status={listings.httpStatus}
          message={listings.httpStatus === 503 ? listings.message : LOAD_FAILED}
          onRetry={retryListings}
        />
      );
    }

    if (!results) return <JobColumns list={<JobListSkeleton />} detail={<JobDetailSkeleton />} />;

    if (results.length === 0) {
      const empty = filtered ? (
        <JobsMessagePanel
          icon={<Search aria-hidden="true" />}
          tone="brand"
          title="No open jobs match these filters"
          action={
            <Button type="button" onClick={clearFilters}>
              <X aria-hidden="true" />
              Clear Filters
            </Button>
          }
        >
          Try another role or location, or clear the filters to see every open job.
        </JobsMessagePanel>
      ) : (
        <JobsMessagePanel icon={<Briefcase aria-hidden="true" />} tone="brand" title="No open jobs yet">
          Recruiters haven’t posted any jobs on <span translate="no">KerjaReady</span> yet. Check back soon.
        </JobsMessagePanel>
      );
      return urlId === null ? empty : <JobColumns list={empty} detail={renderDetail()} />;
    }

    return (
      <JobColumns
        list={
          <ul aria-label="Open jobs" className="space-y-3">
            {results.map((listing) => {
              const id = String(listing.listing_id);
              const current = id === shownId ? (urlId === null ? "true" : "page") : undefined;
              return (
                <JobCard
                  key={listing.listing_id}
                  listing={listing}
                  to={`/candidate/jobs/${id}${search}`}
                  current={current}
                  showRole={role === ALL}
                />
              );
            })}
          </ul>
        }
        detail={renderDetail()}
      />
    );
  }

  return (
    <div className="max-w-5xl">
      <h1 className="text-2xl font-semibold text-balance">Jobs</h1>
      <p className="mt-2 max-w-[65ch] text-base leading-relaxed text-muted-foreground">
        Open listings from recruiters on <span translate="no">KerjaReady</span>, newest first.
      </p>

      {pageError ? (
        <div className="mt-6">
          <ProfileLoadError
            status={pageError.httpStatus}
            message={pageError.httpStatus === 503 ? pageError.message : LOAD_FAILED}
            onRetry={retryPage}
          />
        </div>
      ) : (
        <div className="mt-6">
          {roleList && role !== undefined ? (
            <JobFilters
              roles={roleList}
              role={role}
              location={location}
              roleTriggerRef={roleTrigger}
              onRoleChange={(value) => setParam("role", value)}
              onLocationChange={(value) => setParam("location", value === ALL ? null : value)}
              onClear={clearFilters}
            />
          ) : (
            <JobFiltersSkeleton />
          )}
        </div>
      )}

      {profile.status === "ready" && profile.data.target_role === null && !pageError && (
        <div className="mt-5">
          <TargetRoleBanner />
        </div>
      )}

      <p role="status" className="mt-5 min-h-5 text-sm text-muted-foreground tabular-nums">
        {status}
      </p>

      <div className="mt-3">{renderContent()}</div>
    </div>
  );
}

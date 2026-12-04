import { Link } from "react-router";
import { Briefcase, Send } from "lucide-react";
import ApplicationRow from "@/components/applications/ApplicationRow";
import ApplicationsSkeleton from "@/components/applications/ApplicationsSkeleton";
import ProfileLoadError from "@/components/profile/ProfileLoadError";
import { sectionIconTile } from "@/components/profile/styles";
import { Button } from "@/components/ui/button";
import { useApiData } from "@/hooks/useApiData";
import { usePageTitle } from "@/hooks/usePageTitle";
import { getApplications, type ApplicationStatus } from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";

const LOAD_FAILED = "We couldn’t load your applications. Try again.";
const countChip = "rounded-lg bg-muted px-2 py-0.5 text-sm font-medium text-muted-foreground tabular-nums";

function CountSeparator() {
  return (
    <>
      <span aria-hidden="true"> · </span>
      <span className="sr-only">, </span>
    </>
  );
}

export default function CandidateApplicationsPage() {
  usePageTitle("Applications | KerjaReady");

  const { state, retry } = useApiData(getApplications);
  const applications = state.status === "ready" ? state.data : [];
  const counts: Record<ApplicationStatus, number> = { submitted: 0, accepted: 0, rejected: 0 };
  for (const application of applications) counts[application.status] += 1;

  function renderContent() {
    if (state.status === "loading") return <ApplicationsSkeleton />;
    if (state.status === "error") {
      return (
        <ProfileLoadError
          status={state.httpStatus}
          message={state.httpStatus === 503 ? state.message : LOAD_FAILED}
          onRetry={retry}
        />
      );
    }

    return (
      <section aria-labelledby="your-applications-heading" className="rounded-xl border bg-card">
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 border-b px-6 py-4">
          <div className="flex items-center gap-2">
            <h2 id="your-applications-heading" className="text-xl font-semibold text-balance">
              Your Applications
            </h2>
            <span aria-hidden="true" className={countChip}>
              {formatCount(applications.length)}
            </span>
          </div>
          {applications.length > 0 && (
            <p className="text-sm text-muted-foreground tabular-nums">
              {formatCount(counts.submitted)} submitted
              <CountSeparator />
              {formatCount(counts.accepted)} accepted
              <CountSeparator />
              {formatCount(counts.rejected)} not selected
            </p>
          )}
        </div>

        {applications.length > 0 ? (
          <ul
            aria-label={`${formatCount(applications.length)} ${applications.length === 1 ? "application" : "applications"}`}
            className="divide-y"
          >
            {applications.map((application) => (
              <ApplicationRow key={application.listing_id} application={application} />
            ))}
          </ul>
        ) : (
          <div className="flex flex-col items-center px-6 py-14 text-center">
            <div className={`${sectionIconTile} bg-primary-subtle text-primary`}>
              <Send aria-hidden="true" />
            </div>
            <p className="mt-4 text-base font-medium">You haven’t applied to any jobs yet</p>
            <p className="mt-1 max-w-md text-sm text-muted-foreground">
              Find an open job for your target role and apply with your latest assessed resume.
            </p>
            <div className="mt-5">
              <Button asChild>
                <Link to="/candidate/jobs">
                  <Briefcase aria-hidden="true" />
                  Browse Jobs
                </Link>
              </Button>
            </div>
          </div>
        )}
      </section>
    );
  }

  return (
    <div className="max-w-5xl">
      <h1 className="text-2xl font-semibold text-balance">Applications</h1>
      <p className="mt-2 max-w-[65ch] text-base leading-relaxed text-muted-foreground">
        Jobs you have applied to, newest first, and where each one stands.
      </p>
      <p role="status" className="sr-only">
        {state.status === "loading" ? "Loading your applications…" : ""}
      </p>
      <div className="mt-6">{renderContent()}</div>
    </div>
  );
}

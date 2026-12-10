import type { ApiDataState } from "@/hooks/useApiData";
import { allApplicants, plural } from "./dashboardStats";
import { formatDate } from "./formatDate";
import type { ListingSummary, ListingWithApplicants } from "./listingApi";
import { notReady, type NextStepState } from "./nextStep";

// The recruiter's Next Step: the first rule that applies (KR-240)
export function recruiterNextStep(
  listings: ApiDataState<ListingSummary[]>,
  applications: ApiDataState<ListingWithApplicants[]>,
): NextStepState {
  if (listings.status !== "ready") return notReady(listings);
  if (listings.data.length === 0) {
    return {
      status: "ready",
      next: {
        rule: 1,
        title: "Create Your First Listing",
        line: "Paste a job description and check the detected skills. Candidates with that target role can then apply.",
        button: "Create Listing",
        to: "/recruiter/listings/new",
      },
    };
  }

  if (applications.status !== "ready") return notReady(applications);
  const awaiting = applications.data.flatMap((listing) =>
    listing.applicants
      .filter((applicant) => applicant.status === "submitted")
      .map((applicant) => ({ appliedAt: applicant.applied_at, title: listing.title })),
  );
  if (awaiting.length > 0) {
    const oldest = awaiting.reduce((a, b) => (b.appliedAt < a.appliedAt ? b : a));
    return {
      status: "ready",
      next: {
        rule: 2,
        title: `Review ${plural(awaiting.length, "Applicant", "Applicants")} Awaiting a Decision`,
        line: `The longest wait is since ${formatDate(oldest.appliedAt)}, for ${oldest.title}.`,
        button: "Review Applicants",
        to: "/recruiter/applications",
      },
    };
  }

  return {
    status: "ready",
    next: {
      rule: 3,
      title: "Create Listing",
      line:
        allApplicants(applications.data).length > 0
          ? "Every applicant has a decision. Post another job to reach more candidates."
          : "No applicants are waiting. Post another job to reach more candidates.",
      button: "Create Listing",
      to: "/recruiter/listings/new",
    },
  };
}

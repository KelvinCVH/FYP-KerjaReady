import { useId, type Ref } from "react";
import { ChevronRight, Users } from "lucide-react";
import ApplicantCard from "@/components/applicants/ApplicantCard";
import StatusBadge from "@/components/StatusBadge";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import type { ApplicantInsights } from "@/hooks/useApplicantInsights";
import { orderText, type ApplicantSort } from "@/lib/applicantSort";
import { formatDate } from "@/lib/formatDate";
import type { InsightSkill } from "@/lib/insightText";
import type { Applicant, ListingWithApplicants } from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";
import { employmentTypeLabel } from "@/lib/listingOptions";
import { STATUS } from "@/lib/status";

type ListingApplicantsProps = {
  listing: ListingWithApplicants;
  applicantCount: number;
  toReview: number;
  sort: ApplicantSort;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  triggerRef: Ref<HTMLButtonElement>;
  viewButtonRef: (applicationId: number) => Ref<HTMLButtonElement>;
  onOpenApplicant: (applicant: Applicant, button: HTMLButtonElement, skill?: InsightSkill) => void;
  insights: ApplicantInsights;
};

function Separator() {
  return (
    <>
      <span aria-hidden="true">{" · "}</span>
      <span className="sr-only">, </span>
    </>
  );
}

export default function ListingApplicants({
  listing,
  applicantCount,
  toReview,
  sort,
  open,
  onOpenChange,
  triggerRef,
  viewButtonRef,
  onOpenApplicant,
  insights,
}: ListingApplicantsProps) {
  const headingId = useId();
  const shownCount = listing.applicants.length;
  const details = [listing.role_title, listing.location, employmentTypeLabel(listing.employment_type)];

  return (
    <Collapsible asChild open={open} onOpenChange={onOpenChange}>
      <section aria-labelledby={headingId} className="scroll-mt-8">
        <div className="flex items-center gap-6 rounded-xl border bg-card px-5 py-4">
          <h2 id={headingId} className="-m-2 min-w-0 flex-1">
            <CollapsibleTrigger
              ref={triggerRef}
              className="group flex w-full items-start gap-3 rounded-lg p-2 text-left outline-none hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card"
            >
              <ChevronRight
                aria-hidden="true"
                className="mt-1 size-5 shrink-0 text-muted-foreground transition-transform duration-150 group-data-[state=open]:rotate-90"
              />
              <span className="min-w-0">
                <span className="block text-lg font-semibold text-balance wrap-anywhere">{listing.title}</span>
                <span className="block text-sm font-normal text-muted-foreground">
                  {details.map((detail) => (
                    <span key={detail}>
                      <span className="whitespace-nowrap">{detail}</span>
                      <Separator />
                    </span>
                  ))}
                  <span className="whitespace-nowrap tabular-nums">
                    Posted <time dateTime={listing.posted_at}>{formatDate(listing.posted_at)}</time>
                  </span>
                </span>
              </span>
            </CollapsibleTrigger>
          </h2>

          <div className="flex shrink-0 items-center gap-4 text-sm tabular-nums">
            <p className="inline-flex items-center gap-1.5 font-medium">
              <Users aria-hidden="true" className="size-4 shrink-0" />
              {formatCount(applicantCount)} {applicantCount === 1 ? "applicant" : "applicants"}
            </p>
            {applicantCount > 0 && <p className="text-muted-foreground">{formatCount(toReview)} to review</p>}
            <StatusBadge {...(listing.status === "open" ? STATUS.open : STATUS.closed)} />
          </div>
        </div>

        <CollapsibleContent className="pt-3 pl-7">
          {shownCount < applicantCount && (
            <p className="mb-2 text-sm text-muted-foreground tabular-nums">
              Showing {formatCount(shownCount)} of {formatCount(applicantCount)} applicants
            </p>
          )}
          {shownCount > 0 ? (
            <ul
              aria-label={`${formatCount(shownCount)} ${shownCount === 1 ? "applicant" : "applicants"}, ${orderText(sort)}`}
              className="grid grid-cols-2 gap-3"
            >
              {listing.applicants.map((applicant) => (
                <ApplicantCard
                  key={applicant.application_id}
                  applicant={applicant}
                  insight={insights.insightOf(applicant)}
                  insightPending={insights.isPending(applicant.application_id)}
                  insightError={insights.errorOf(applicant.application_id)}
                  viewButtonRef={viewButtonRef(applicant.application_id)}
                  onOpen={(button) => onOpenApplicant(applicant, button)}
                  onStartInsight={() => insights.start(applicant.application_id)}
                  onSelectSkill={(skill, button) => onOpenApplicant(applicant, button, skill)}
                />
              ))}
            </ul>
          ) : (
            <p className="rounded-xl border border-dashed px-5 py-4 text-sm text-muted-foreground">
              No applicants yet. Candidates who apply to this listing appear here.
            </p>
          )}
        </CollapsibleContent>
      </section>
    </Collapsible>
  );
}

import type { Ref } from "react";
import { Link } from "react-router";
import { ChevronRight, CircleSlash, Pencil } from "lucide-react";
import StatusBadge from "@/components/StatusBadge";
import { Button } from "@/components/ui/button";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { formatDate } from "@/lib/formatDate";
import type { ListingSummary } from "@/lib/listingApi";
import { formatCount } from "@/lib/listingDetails";
import { employmentTypeLabel } from "@/lib/listingOptions";
import { STATUS } from "@/lib/status";

type ListingRowProps = {
  listing: ListingSummary;
  triggerRef: Ref<HTMLButtonElement>;
  onClose: (button: HTMLButtonElement) => void;
};

const countChip = "rounded-lg bg-muted px-2 py-0.5 text-sm font-medium text-muted-foreground tabular-nums";

export default function ListingRow({ listing, triggerRef, onClose }: ListingRowProps) {
  const open = listing.status === "open";
  const details = [listing.role_title, listing.location, employmentTypeLabel(listing.employment_type)];
  const applicants = listing.applicant_count;
  const skillCount = listing.skills.length;

  return (
    <Collapsible asChild>
      <li className="px-6 py-4">
        <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:gap-6">
          <h3 className="-m-2 min-w-0 xl:flex-1">
            <CollapsibleTrigger
              ref={triggerRef}
              className="group flex w-full items-start gap-3 rounded-lg p-2 text-left outline-none hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card"
            >
              <ChevronRight
                aria-hidden="true"
                className="mt-0.5 size-5 shrink-0 text-muted-foreground transition-transform duration-150 group-data-[state=open]:rotate-90"
              />
              <span className="min-w-0">
                <span className="block text-base font-semibold text-balance break-words">{listing.title}</span>
                <span className="block text-sm font-normal text-muted-foreground">
                  {details.map((detail, index) => (
                    <span key={index}>
                      {index > 0 && (
                        <>
                          <span aria-hidden="true">{" · "}</span>
                          <span className="sr-only">, </span>
                        </>
                      )}
                      <span className="whitespace-nowrap">{detail}</span>
                    </span>
                  ))}
                </span>
              </span>
            </CollapsibleTrigger>
          </h3>

          <div className="flex flex-wrap items-center gap-x-5 gap-y-3 pl-8 xl:flex-nowrap xl:gap-5 xl:pl-0">
            <p className="text-sm text-muted-foreground tabular-nums xl:w-36">
              Posted <time dateTime={listing.posted_at}>{formatDate(listing.posted_at)}</time>
            </p>
            <p className="text-sm xl:w-36">
              <Link
                to={`/recruiter/applications?listing=${listing.listing_id}`}
                className="relative rounded-md font-medium text-primary tabular-nums underline-offset-4 outline-none before:absolute before:-inset-x-1 before:-inset-y-3 before:content-[''] hover:text-primary-hover hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card"
              >
                View Applicants ({formatCount(applicants)})<span className="sr-only"> for {listing.title}</span>
              </Link>
            </p>
            <div className="xl:w-24">
              <StatusBadge {...(open ? STATUS.open : STATUS.closed)} />
            </div>
            {open ? (
              <div className="flex basis-full gap-2 sm:basis-auto xl:w-44 xl:justify-end">
                <Button asChild variant="outline">
                  <Link to={`/recruiter/listings/${listing.listing_id}/edit`}>
                    <Pencil aria-hidden="true" />
                    <span>
                      Edit<span className="sr-only"> {listing.title}</span>
                    </span>
                  </Link>
                </Button>
                <Button type="button" variant="outline" onClick={(event) => onClose(event.currentTarget)}>
                  <CircleSlash aria-hidden="true" />
                  <span>
                    Close<span className="sr-only"> {listing.title}</span>
                  </span>
                </Button>
              </div>
            ) : (
              <div aria-hidden="true" className="hidden xl:block xl:w-44" />
            )}
          </div>
        </div>

        <CollapsibleContent className="pl-8">
          <div className="space-y-5 pt-5 pb-2">
            <div>
              <div className="flex items-center gap-2">
                <h4 className="text-sm font-semibold">Required Skills</h4>
                <span aria-hidden="true" className={countChip}>
                  {formatCount(skillCount)}
                </span>
              </div>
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
            </div>
            <div>
              <h4 className="text-sm font-semibold">Job Description</h4>
              <p className="mt-2 max-w-[65ch] text-sm leading-relaxed break-words whitespace-pre-line">
                {listing.description}
              </p>
            </div>
          </div>
        </CollapsibleContent>
      </li>
    </Collapsible>
  );
}

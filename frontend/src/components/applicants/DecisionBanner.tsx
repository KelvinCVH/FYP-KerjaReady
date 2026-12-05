import type { Ref } from "react";
import { cn } from "cn";
import { badgeVariants } from "@/components/ui/badge";
import { formatDate } from "@/lib/formatDate";
import type { Applicant } from "@/lib/listingApi";
import { STATUS } from "@/lib/status";

type DecisionBannerProps = {
  status: Exclude<Applicant["status"], "submitted">;
  decidedAt: string | null;
  ref?: Ref<HTMLParagraphElement>;
  className?: string;
};

export default function DecisionBanner({ status, decidedAt, ref, className }: DecisionBannerProps) {
  const { variant, icon: Icon, label } = STATUS[status];

  return (
    <p
      ref={ref}
      tabIndex={-1}
      className={cn(
        badgeVariants({ variant }),
        "flex h-11 w-full justify-center gap-2 px-3 outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card",
        className,
      )}
    >
      <Icon aria-hidden="true" />
      <span className="tabular-nums">
        {label}
        {decidedAt && (
          <>
            {" "}
            on <time dateTime={decidedAt}>{formatDate(decidedAt)}</time>
          </>
        )}
      </span>
    </p>
  );
}

import type { VariantProps } from "class-variance-authority";
import {
  CircleAlert,
  CircleCheck,
  CircleDashed,
  CircleDot,
  CircleSlash,
  CircleX,
  Clock,
  LoaderCircle,
  type LucideIcon,
} from "lucide-react";
import type { badgeVariants } from "@/components/ui/badge";
import type { ApplicationStatus } from "@/lib/listingApi";
import type { AssessmentStatus } from "@/lib/resumeApi";

export type Status = {
  variant: NonNullable<VariantProps<typeof badgeVariants>["variant"]>;
  icon: LucideIcon;
  label: string;
};

export const STATUS = {
  evidenced: { variant: "success", icon: CircleCheck, label: "Evidenced" },
  notEvidenced: { variant: "neutral", icon: CircleDashed, label: "Not evidenced" },
  submitted: { variant: "neutral", icon: Clock, label: "Submitted" },
  accepted: { variant: "success", icon: CircleCheck, label: "Accepted" },
  rejected: { variant: "rejected", icon: CircleX, label: "Rejected" },
  open: { variant: "success", icon: CircleDot, label: "Open" },
  closed: { variant: "neutral", icon: CircleSlash, label: "Closed" },
} satisfies Record<string, Status>;

export const APPLICATION_STATUS: Record<ApplicationStatus, Status> = {
  submitted: STATUS.submitted,
  accepted: STATUS.accepted,
  rejected: { ...STATUS.rejected, label: "Not selected" },
};

const inProgress: Status ={ variant: "progress", icon: LoaderCircle, label: "In progress" };

export const ASSESSMENT_STATUS: Record<AssessmentStatus, Status> = {
  uploaded: inProgress,
  reading: inProgress,
  rating: inProgress,
  done: { variant: "success", icon: CircleCheck, label: "Assessed" },
  failed: { variant: "error", icon: CircleAlert, label: "Failed" },
  timed_out: { variant: "warning", icon: Clock, label: "Timed out" },
};

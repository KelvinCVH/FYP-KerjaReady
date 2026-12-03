import type { ReactNode } from "react";
import { Link } from "react-router";
import { FileText } from "lucide-react";
import { cn } from "cn";

type UploadResumeNoticeProps = {
  inset?: boolean;
  children: ReactNode;
};

export default function UploadResumeNotice({ inset = false, children }: UploadResumeNoticeProps) {
  return (
    <div
      className={cn(
        "flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl px-4 py-3",
        inset ? "bg-background" : "border bg-card",
      )}
    >
      <FileText aria-hidden="true" className="size-5 shrink-0 text-primary" />
      <p className="min-w-0 flex-1 text-sm">{children}</p>
      <Link
        to="/candidate/resume"
        className={cn(
          "relative rounded-md text-sm font-medium text-primary underline-offset-4 outline-none before:absolute before:-inset-x-1 before:-inset-y-3.5 before:content-[''] hover:text-primary-hover hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2",
          inset ? "focus-visible:ring-offset-background" : "focus-visible:ring-offset-card",
        )}
      >
        Go to Resume
      </Link>
    </div>
  );
}

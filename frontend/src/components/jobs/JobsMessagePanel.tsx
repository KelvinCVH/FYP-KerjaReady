import type { ReactNode } from "react";
import { cn } from "cn";
import { sectionIconTile } from "@/components/profile/styles";

type JobsMessagePanelProps = {
  icon: ReactNode;
  tone: "brand" | "neutral";
  title: string;
  children: ReactNode;
  action?: ReactNode;
};

export default function JobsMessagePanel({ icon, tone, title, children, action }: JobsMessagePanelProps) {
  return (
    <div className="flex flex-col items-center rounded-xl border bg-card px-6 py-12 text-center">
      <div
        className={cn(
          sectionIconTile,
          "size-11",
          tone === "brand" ? "bg-primary-subtle text-primary" : "bg-muted text-foreground",
        )}
      >
        {icon}
      </div>
      <p className="mt-4 text-lg font-semibold text-balance">{title}</p>
      <p className="mt-1 max-w-md text-base leading-relaxed text-pretty text-muted-foreground">{children}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

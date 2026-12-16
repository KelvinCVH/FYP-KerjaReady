import type { ReactNode } from "react";
import { cn } from "cn";
import { profileCard, sectionIconTile } from "@/components/profile/styles";

type SkillGapEmptyStateProps = {
  icon: ReactNode;
  tone?: "brand" | "neutral";
  children: ReactNode;
  action: ReactNode;
};

export default function SkillGapEmptyState({ icon, tone = "brand", children, action }: SkillGapEmptyStateProps) {
  return (
    <div className={`${profileCard} flex flex-col items-center px-6 py-12 text-center`}>
      <div
        className={cn(
          sectionIconTile,
          "size-12 [&_svg]:size-6",
          tone === "brand" ? "bg-primary-subtle text-primary" : "bg-muted text-foreground",
        )}
      >
        {icon}
      </div>
      <p className="mt-4 max-w-md text-base leading-relaxed text-balance">{children}</p>
      <div className="mt-5">{action}</div>
    </div>
  );
}

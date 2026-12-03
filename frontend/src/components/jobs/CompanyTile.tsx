import { cn } from "cn";
import { letterTile } from "@/lib/roadmapText";

type CompanyTileProps = {
  company: string;
  size?: "md" | "lg";
};

export default function CompanyTile({ company, size = "md" }: CompanyTileProps) {
  return (
    <span
      aria-hidden="true"
      className={cn(
        "flex shrink-0 items-center justify-center rounded-lg bg-primary-subtle font-semibold text-primary",
        size === "md" ? "size-11 text-sm" : "size-14 text-lg",
      )}
    >
      {letterTile(company)}
    </span>
  );
}

import { cn } from "cn";
import { letterTile } from "@/lib/roadmapText";

type ApplicantAvatarProps = {
  name: string;
  size?: "default" | "lg";
};

export default function ApplicantAvatar({ name, size = "default" }: ApplicantAvatarProps) {
  return (
    <span
      aria-hidden="true"
      translate="no"
      className={cn(
        "flex shrink-0 items-center justify-center rounded-full bg-muted font-semibold text-zinc-700",
        size === "lg" ? "size-12 text-base" : "size-10 text-sm",
      )}
    >
      {letterTile(name)}
    </span>
  );
}

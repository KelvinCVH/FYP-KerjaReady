import { useState } from "react";
import { cn } from "cn";
import { letterTile } from "@/lib/roadmapText";
import { skillLogoUrl } from "@/lib/skillLogos";

type SkillTileProps = {
  skill: string;
  selected?: boolean;
};

const tile = "flex size-11 shrink-0 items-center justify-center rounded-lg";

export default function SkillTile({ skill, selected = false }: SkillTileProps) {
  const logo = skillLogoUrl(skill);
  const [failedLogo, setFailedLogo] = useState<string | null>(null);

  if (logo && failedLogo !== logo) {
    return (
      <span aria-hidden="true" className={cn(tile, "border bg-card")}>
        <img
          src={logo}
          alt=""
          width={32}
          height={28}
          decoding="async"
          draggable={false}
          className="h-7 w-8 object-contain"
          onError={() => setFailedLogo(logo)}
        />
      </span>
    );
  }

  return (
    <span
      aria-hidden="true"
      className={cn(
        tile,
        "text-sm font-semibold",
        selected ? "bg-zinc-700 text-white" : "bg-primary-subtle text-primary",
      )}
    >
      {letterTile(skill)}
    </span>
  );
}

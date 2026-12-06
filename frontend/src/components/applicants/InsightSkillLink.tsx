import { cn } from "cn";
import type { InsightSkill } from "@/lib/insightText";

type InsightSkillLinkProps = {
  text: string;
  skill: InsightSkill;
  onSelect: (skill: InsightSkill, button: HTMLButtonElement) => void;
};

export default function InsightSkillLink({ text, skill, onSelect }: InsightSkillLinkProps) {
  return (
    <button
      type="button"
      translate="no"
      aria-haspopup="dialog"
      aria-label={`${skill.name}, ${skill.evidenced ? "evidenced" : "not evidenced"}: show in Required Skills`}
      className={cn(
        "inline cursor-pointer rounded-md underline underline-offset-2 outline-none transition-colors duration-150 focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card",
        skill.evidenced
          ? "text-primary decoration-solid hover:text-primary-hover"
          : "text-zinc-700 decoration-dashed hover:text-zinc-900",
      )}
      onClick={(event) => onSelect(skill, event.currentTarget)}
    >
      {text}
    </button>
  );
}

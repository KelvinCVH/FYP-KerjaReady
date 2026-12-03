import { useId } from "react";
import { CircleCheck, CircleDashed } from "lucide-react";
import { cn } from "cn";
import { formatCount } from "@/lib/listingDetails";

const countChip = "rounded-lg bg-muted px-2 py-0.5 text-sm font-medium text-muted-foreground tabular-nums";

type RequiredSkillsProps = {
  skills: string[];
  evidenced?: string[];
  notEvidenced?: string[];
};

type SkillGroupProps = {
  kind: "evidenced" | "not_evidenced";
  skills: string[];
};

function SkillGroup({ kind, skills }: SkillGroupProps) {
  const headingId = useId();
  const evidenced = kind === "evidenced";
  const Icon = evidenced ? CircleCheck : CircleDashed;

  return (
    <div>
      <h4
        id={headingId}
        className={cn(
          "flex items-center gap-2 text-sm font-semibold text-balance",
          evidenced ? "text-emerald-800" : "text-zinc-700",
        )}
      >
        <Icon aria-hidden="true" className="size-4 shrink-0" />
        <span>
          {evidenced ? "Evidenced in Your Resume" : "Not Evidenced in Your Resume"}{" "}
          <span className="tabular-nums">({formatCount(skills.length)})</span>
        </span>
      </h4>
      {!evidenced && (
        <p className="mt-1 text-sm text-muted-foreground">
          If you have any of these skills, show them in your resume with what you built using them.
        </p>
      )}
      <ul aria-labelledby={headingId} className="mt-2 flex flex-wrap gap-2">
        {skills.map((skill) => (
          <li
            key={skill}
            translate="no"
            className={cn(
              "rounded-lg px-2.5 py-1 text-sm",
              evidenced ? "bg-emerald-50 text-emerald-800" : "bg-zinc-100 text-zinc-700",
            )}
          >
            {skill}
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function RequiredSkills({ skills, evidenced, notEvidenced }: RequiredSkillsProps) {
  const count = skills.length;
  const split = evidenced !== undefined && notEvidenced !== undefined;

  return (
    <div className="mt-5">
      <div className="flex items-center gap-2">
        <h3 className="text-base font-semibold text-balance">Required Skills</h3>
        <span aria-hidden="true" className={countChip}>
          {formatCount(count)}
        </span>
      </div>
      {split
        ? (evidenced.length > 0 || notEvidenced.length > 0) && (
            <div className="mt-3 space-y-4">
              {evidenced.length > 0 && <SkillGroup kind="evidenced" skills={evidenced} />}
              {notEvidenced.length > 0 && <SkillGroup kind="not_evidenced" skills={notEvidenced} />}
            </div>
          )
        : count > 0 && (
            <ul
              aria-label={`${count} required ${count === 1 ? "skill" : "skills"}`}
              className="mt-3 flex flex-wrap gap-2"
            >
              {skills.map((skill) => (
                <li key={skill} translate="no" className="rounded-lg bg-muted px-2.5 py-1 text-sm">
                  {skill}
                </li>
              ))}
            </ul>
          )}
    </div>
  );
}

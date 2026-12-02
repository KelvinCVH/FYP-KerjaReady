import { useMemo, useRef, useState, type Ref } from "react";
import { flushSync } from "react-dom";
import { ArrowLeft, CircleAlert, Info, Lock, Search } from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import LoadingButton from "@/components/LoadingButton";
import { Button } from "@/components/ui/button";
import type { ApiDataState } from "@/hooks/useApiData";
import type { Skill } from "@/lib/listingApi";
import ListingSummaryCard from "./ListingSummaryCard";
import RequiredSkillRow, { type ChosenSkill } from "./RequiredSkillRow";
import SkillSearch from "./SkillSearch";

type RequiredSkillsStepProps = {
  title: string;
  summary: string[];
  skills: ChosenSkill[];
  detectedCount: number;
  skillList: ApiDataState<Skill[]>;
  noSkillsError: string | null;
  saveError: string | null;
  saving: boolean;
  saveLabel: string;
  savingLabel: string;
  saveNote: string;
  locked: boolean;
  headingRef: Ref<HTMLHeadingElement>;
  onAdd: (skill: Skill) => void;
  onRemove: (skillId: number) => void;
  onRetrySkillList: () => void;
  onEdit: () => void;
  onSave: () => void;
};

export default function RequiredSkillsStep({
  title,
  summary,
  skills,
  detectedCount,
  skillList,
  noSkillsError,
  saveError,
  saving,
  saveLabel,
  savingLabel,
  saveNote,
  locked,
  headingRef,
  onAdd,
  onRemove,
  onRetrySkillList,
  onEdit,
  onSave,
}: RequiredSkillsStepProps) {
  const searchRef = useRef<HTMLInputElement>(null);
  const removeButtons = useRef(new Map<number, HTMLButtonElement>());
  const [announcement, setAnnouncement] = useState("");
  const chosenIds = useMemo(() => new Set(skills.map((skill) => skill.skill_id)), [skills]);

  function add(skill: Skill) {
    onAdd(skill);
    setAnnouncement(`Added ${skill.name}.`);
  }

  function remove(index: number) {
    const skill = skills[index];
    const next = skills[index + 1] ?? skills[index - 1];
    flushSync(() => onRemove(skill.skill_id));
    setAnnouncement(`Removed ${skill.name}.`);
    const target = next ? removeButtons.current.get(next.skill_id) : searchRef.current;
    target?.focus();
  }

  function removeRef(skillId: number) {
    return (element: HTMLButtonElement | null) => {
      if (element) removeButtons.current.set(skillId, element);
      else removeButtons.current.delete(skillId);
    };
  }

  return (
    <div className="space-y-6">
      <ListingSummaryCard title={title} details={summary} onEdit={onEdit} />

      {locked ? (
        <p className="flex gap-3 rounded-xl bg-muted px-4 py-3 text-sm leading-relaxed text-muted-foreground">
          <Lock aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-foreground" />
          <span>
            <strong className="font-medium text-foreground">Skills are locked because candidates have applied.</strong>{" "}
            Their match scores are based on these skills. You can still edit the job details.
          </span>
        </p>
      ) : (
        <p className="flex gap-2 text-sm leading-relaxed text-muted-foreground">
          <Info aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
          <span>
            Skills were found by automated matching of your description, so check them. Remove any the job does not
            require and add any that were missed. Match scores for this listing are based on these skills.
          </span>
        </p>
      )}

      <section aria-labelledby="required-skills-heading" className="rounded-xl border bg-card">
        <div className="p-6">
          <div className="flex items-center gap-3">
            <h2
              id="required-skills-heading"
              ref={headingRef}
              tabIndex={-1}
              className="rounded-md text-xl font-semibold text-balance outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card"
            >
              Required Skills
            </h2>
            <span
              aria-hidden="true"
              className="rounded-lg bg-muted px-2 py-0.5 text-sm font-medium text-muted-foreground tabular-nums"
            >
              {skills.length}
            </span>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">Each detected skill shows the description line it was found in.</p>
          {!locked && (
            <div className="mt-5">
              <SkillSearch
                skills={skillList}
                chosenIds={chosenIds}
                inputRef={searchRef}
                onAdd={add}
                onRetry={onRetrySkillList}
              />
            </div>
          )}
        </div>

        {skills.length > 0 ? (
          <ul aria-label={`${skills.length} required ${skills.length === 1 ? "skill" : "skills"}`} className="divide-y border-t">
            {skills.map((skill, index) => (
              <RequiredSkillRow
                key={skill.skill_id}
                skill={skill}
                removeRef={removeRef(skill.skill_id)}
                onRemove={locked ? undefined : () => remove(index)}
              />
            ))}
          </ul>
        ) : (
          <div className="flex flex-col items-center border-t px-6 py-10 text-center">
            <Search aria-hidden="true" className="size-6 text-foreground" />
            <p className="mt-3 text-base font-medium">
              {detectedCount === 0 ? "No skills were found in the description" : "No skills chosen"}
            </p>
            <p className="mt-1 max-w-md text-sm text-muted-foreground">
              {detectedCount === 0
                ? "Add the skills this job requires above, or edit the description to name the tools and skills it needs."
                : "Add the skills this job requires above."}
            </p>
          </div>
        )}
      </section>

      <div className="space-y-6">
        {noSkillsError && (
          <p role="alert" className="flex justify-end gap-2 text-sm text-destructive">
            <CircleAlert aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
            <span>{noSkillsError}</span>
          </p>
        )}
        {saveError && <FormAlert message={saveError} />}

        <div className="flex flex-wrap items-center gap-x-6 gap-y-4">
          <Button type="button" variant="outline" onClick={onEdit}>
            <ArrowLeft aria-hidden="true" />
            Back
          </Button>
          <p className="order-first w-full text-sm text-muted-foreground sm:order-none sm:ml-auto sm:w-auto sm:max-w-xs">
            {saveNote}
          </p>
          <LoadingButton
            type="button"
            className="ml-auto sm:ml-0"
            pending={saving}
            pendingLabel={savingLabel}
            onClick={onSave}
          >
            {saveLabel}
          </LoadingButton>
        </div>
      </div>

      <p aria-live="polite" className="sr-only">
        {announcement}
      </p>
    </div>
  );
}

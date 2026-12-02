import { useCallback, useId, useMemo, useState, type RefObject } from "react";
import { CircleAlert, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Command, CommandEmpty, CommandInput, CommandItem, CommandList } from "@/components/ui/command";
import { Label } from "@/components/ui/label";
import { Popover, PopoverAnchor, PopoverContent } from "@/components/ui/popover";
import type { ApiDataState } from "@/hooks/useApiData";
import type { Skill } from "@/lib/listingApi";
import { rankSkills } from "@/lib/rankSkills";

const NO_SKILLS: Skill[] = [];

type SkillSearchProps = {
  skills: ApiDataState<Skill[]>;
  chosenIds: Set<number>;
  inputRef: RefObject<HTMLInputElement | null>;
  onAdd: (skill: Skill) => void;
  onRetry: () => void;
};

export default function SkillSearch({ skills, chosenIds, inputRef, onAdd, onRetry }: SkillSearchProps) {
  const helperId = useId();
  const errorId = useId();
  const [query, setQuery] = useState("");
  const [anchor, setAnchor] = useState<HTMLDivElement | null>(null);
  const [inputId, setInputId] = useState<string>();
  const all = skills.status === "ready" ? skills.data : NO_SKILLS;
  const results = useMemo(() => rankSkills(all, query, chosenIds), [all, query, chosenIds]);
  const open = skills.status === "ready" && query.trim().length > 0;

  const setInput = useCallback(
    (element: HTMLInputElement | null) => {
      inputRef.current = element;
      setInputId(element?.id);
    },
    [inputRef],
  );

  function choose(skill: Skill) {
    onAdd(skill);
    setQuery("");
    inputRef.current?.focus();
  }

  return (
    <div className="space-y-2">
      <Label htmlFor={inputId}>Add a Skill</Label>
      <Command shouldFilter={false} loop label="Add a Skill">
        <Popover open={open} onOpenChange={(next) => !next && setQuery("")}>
          <PopoverAnchor asChild>
            <div ref={setAnchor}>
              <CommandInput
                ref={setInput}
                name="skill-search"
                value={query}
                onValueChange={setQuery}
                placeholder="Search skills, e.g. Kubernetes…"
                disabled={skills.status !== "ready"}
                aria-describedby={skills.status === "error" ? `${errorId} ${helperId}` : helperId}
              />
            </div>
          </PopoverAnchor>
          <PopoverContent
            side="bottom"
            avoidCollisions={false}
            className="max-h-(--radix-popover-content-available-height) w-(--radix-popover-trigger-width) overflow-y-auto overscroll-contain"
            onOpenAutoFocus={(event) => event.preventDefault()}
            onCloseAutoFocus={(event) => event.preventDefault()}
            onInteractOutside={(event) => {
              if (anchor?.contains(event.target as Node)) event.preventDefault();
            }}
          >
            <CommandList aria-label="Matching skills">
              <CommandEmpty>No skills match “{query.trim()}”.</CommandEmpty>
              {results.map((skill) => (
                <CommandItem key={skill.skill_id} value={String(skill.skill_id)} onSelect={() => choose(skill)}>
                  <Plus aria-hidden="true" className="text-primary" />
                  <span translate="no">{skill.name}</span>
                </CommandItem>
              ))}
            </CommandList>
          </PopoverContent>
        </Popover>
      </Command>
      {skills.status === "error" && (
        <div className="space-y-3 pt-1">
          <p id={errorId} className="flex gap-2 text-sm text-destructive">
            <CircleAlert aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
            <span>{skills.httpStatus === 503 ? skills.message : "We couldn’t load the skill list. Try again."}</span>
          </p>
          <Button type="button" variant="outline" onClick={onRetry}>
            Try Again
          </Button>
        </div>
      )}
      <p id={helperId} className="text-sm text-muted-foreground">
        Choose from the <span translate="no">KerjaReady</span> skill list, so candidates are matched on the same skill
        names.
      </p>
    </div>
  );
}

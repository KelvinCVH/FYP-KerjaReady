import type { Ref } from "react";
import { Plus, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { ListingSkill } from "@/lib/listingApi";

export type ChosenSkill = ListingSkill;

type RequiredSkillRowProps = {
  skill: ChosenSkill;
  removeRef: Ref<HTMLButtonElement>;
  onRemove?: () => void;
};

export default function RequiredSkillRow({ skill, removeRef, onRemove }: RequiredSkillRowProps) {
  return (
    <li className="flex items-center gap-4 px-6 py-3">
      <div className="min-w-0 flex-1">
        <p translate="no" className="text-base break-words">
          {skill.name}
        </p>
        {skill.line === null ? (
          <Badge variant="neutral" className="mt-1">
            <Plus aria-hidden="true" />
            Added by you
          </Badge>
        ) : (
          <p className="mt-0.5 line-clamp-2 text-sm break-words text-muted-foreground">
            Found in “{skill.line}”
          </p>
        )}
      </div>
      {onRemove && (
        <Button
          ref={removeRef}
          type="button"
          variant="ghost"
          size="icon"
          aria-label={`Remove ${skill.name}`}
          onClick={onRemove}
        >
          <X aria-hidden="true" />
        </Button>
      )}
    </li>
  );
}

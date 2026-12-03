import { useId, type Ref } from "react";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { BEST_MATCH, NEWEST, type JobSort } from "@/lib/jobFilters";

type JobSortSelectProps = {
  sort: JobSort;
  triggerRef: Ref<HTMLButtonElement>;
  onSortChange: (sort: JobSort) => void;
};

export default function JobSortSelect({ sort, triggerRef, onSortChange }: JobSortSelectProps) {
  const labelId = useId();
  const triggerId = useId();

  return (
    <div className="flex shrink-0 items-center gap-3">
      <Label id={labelId} htmlFor={triggerId}>
        Sort By
      </Label>
      <Select value={sort} onValueChange={(value) => onSortChange(value === BEST_MATCH ? BEST_MATCH : NEWEST)}>
        <SelectTrigger
          ref={triggerRef}
          id={triggerId}
          aria-labelledby={`${labelId} ${triggerId}`}
          className="w-42"
        >
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value={NEWEST}>Newest</SelectItem>
          <SelectItem value={BEST_MATCH}>Best match</SelectItem>
        </SelectContent>
      </Select>
    </div>
  );
}

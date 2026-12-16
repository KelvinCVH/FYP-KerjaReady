import { useId } from "react";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { APPLICANT_SORT_OPTIONS, readApplicantSort, type ApplicantSort } from "@/lib/applicantSort";

type ApplicantSortSelectProps = {
  sort: ApplicantSort;
  onSortChange: (sort: ApplicantSort) => void;
};

export default function ApplicantSortSelect({ sort, onSortChange }: ApplicantSortSelectProps) {
  const labelId = useId();
  const triggerId = useId();

  return (
    <div className="flex shrink-0 items-center gap-3">
      <Label id={labelId} htmlFor={triggerId}>
        Sort Applicants By
      </Label>
      <Select value={sort} onValueChange={(value) => onSortChange(readApplicantSort(value))}>
        <SelectTrigger id={triggerId} aria-labelledby={`${labelId} ${triggerId}`} className="w-42">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {Object.entries(APPLICANT_SORT_OPTIONS).map(([value, { label }]) => (
            <SelectItem key={value} value={value}>
              {label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}

import { useId, type Ref } from "react";
import { X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { ALL, type RoleFilter } from "@/lib/jobFilters";
import { LOCATIONS } from "@/lib/listingOptions";
import type { Role } from "@/lib/profileApi";

type JobFiltersProps = {
  roles: Role[];
  role: RoleFilter;
  location: string | null;
  roleTriggerRef: Ref<HTMLButtonElement>;
  onRoleChange: (value: string) => void;
  onLocationChange: (value: string) => void;
  onClear: () => void;
};

export default function JobFilters({
  roles,
  role,
  location,
  roleTriggerRef,
  onRoleChange,
  onLocationChange,
  onClear,
}: JobFiltersProps) {
  const roleLabelId = useId();
  const roleTriggerId = useId();
  const locationLabelId = useId();
  const locationTriggerId = useId();
  const filtered = role !== ALL || location !== null;

  return (
    <div className="flex flex-wrap items-end gap-x-4 gap-y-3">
      <div className="w-64">
        <Label id={roleLabelId} htmlFor={roleTriggerId} className="mb-2">
          Role
        </Label>
        <Select value={String(role)} onValueChange={onRoleChange}>
          <SelectTrigger ref={roleTriggerRef} id={roleTriggerId} aria-labelledby={`${roleLabelId} ${roleTriggerId}`}>
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All roles</SelectItem>
            {roles.map((item) => (
              <SelectItem key={item.role_id} value={String(item.role_id)}>
                {item.title}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="w-56">
        <Label id={locationLabelId} htmlFor={locationTriggerId} className="mb-2">
          Location
        </Label>
        <Select value={location ?? ALL} onValueChange={onLocationChange}>
          <SelectTrigger id={locationTriggerId} aria-labelledby={`${locationLabelId} ${locationTriggerId}`}>
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All locations</SelectItem>
            {LOCATIONS.map((item) => (
              <SelectItem key={item} value={item}>
                {item}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {filtered && (
        <Button type="button" variant="ghost" onClick={onClear}>
          <X aria-hidden="true" />
          Clear Filters
        </Button>
      )}
    </div>
  );
}

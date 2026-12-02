import { useRef, type FormEvent, type Ref } from "react";
import { Link } from "react-router";
import { ArrowRight, Building2 } from "lucide-react";
import FormAlert from "@/components/auth/FormAlert";
import FormField from "@/components/auth/FormField";
import LoadingButton from "@/components/LoadingButton";
import { profileCard } from "@/components/profile/styles";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  FIELD_ORDER,
  characterCount,
  formatCount,
  validateDetails,
  type ListingDetails,
  type ListingErrors,
  type ListingField,
} from "@/lib/listingDetails";
import { DESCRIPTION_MAX, EMPLOYMENT_TYPES, LOCATIONS } from "@/lib/listingOptions";
import type { Role } from "@/lib/profileApi";

type JobDetailsStepProps = {
  details: ListingDetails;
  errors: ListingErrors;
  roles: Role[];
  companyName: string | null | undefined;
  detecting: boolean;
  detectError: string | null;
  submitLabel: string;
  headingRef: Ref<HTMLHeadingElement>;
  onChange: (field: ListingField, value: string) => void;
  onErrors: (errors: ListingErrors) => void;
  onDetect: () => void;
};

const selectTrigger = "h-11 text-base aria-invalid:border-destructive";

export default function JobDetailsStep({
  details,
  errors,
  roles,
  companyName,
  detecting,
  detectError,
  submitLabel,
  headingRef,
  onChange,
  onErrors,
  onDetect,
}: JobDetailsStepProps) {
  const controls = useRef<Partial<Record<ListingField, HTMLElement | null>>>({});
  const descriptionCount = characterCount(details.description.trim());

  function setControl(field: ListingField) {
    return (element: HTMLElement | null) => {
      controls.current[field] = element;
    };
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (detecting) return;
    const found = validateDetails(details);
    onErrors(found);
    const first = FIELD_ORDER.find((field) => found[field]);
    if (first) {
      controls.current[first]?.focus();
      return;
    }
    onDetect();
  }

  return (
    <form noValidate onSubmit={handleSubmit} className={profileCard}>
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
        <h2
          ref={headingRef}
          tabIndex={-1}
          className="rounded-md text-xl font-semibold text-balance outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card"
        >
          Job Details
        </h2>
        {companyName === undefined && <Skeleton className="h-5 w-56" />}
        {companyName && (
          <p className="flex min-w-0 items-center gap-2 text-sm text-muted-foreground">
            <Building2 aria-hidden="true" className="size-4 shrink-0" />
            <span className="min-w-0 break-words">
              Posting as{" "}
              <span translate="no" className="font-medium text-foreground">
                {companyName}
              </span>
            </span>
          </p>
        )}
      </div>

      <div className="mt-6 space-y-6">
        <FormField id="listing-title" label="Job Title" error={errors.title}>
          {(aria) => (
            <Input
              {...aria}
              ref={setControl("title")}
              id="listing-title"
              name="title"
              autoComplete="off"
              placeholder="e.g. Junior Backend Developer…"
              value={details.title}
              onChange={(event) => onChange("title", event.target.value)}
            />
          )}
        </FormField>

        <FormField
          id="listing-role"
          label="Role"
          error={errors.roleId}
          helper="Candidates who target this role will see the listing."
        >
          {(aria) => (
            <Select name="role_id" value={details.roleId} onValueChange={(value) => onChange("roleId", value)}>
              <SelectTrigger {...aria} ref={setControl("roleId")} id="listing-role" className={selectTrigger}>
                <SelectValue placeholder="Choose a role…" />
              </SelectTrigger>
              <SelectContent>
                {roles.map((role) => (
                  <SelectItem key={role.role_id} value={String(role.role_id)}>
                    {role.title}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
        </FormField>

        <div className="grid gap-6 sm:grid-cols-2">
          <FormField id="listing-location" label="Location" error={errors.location}>
            {(aria) => (
              <Select name="location" value={details.location} onValueChange={(value) => onChange("location", value)}>
                <SelectTrigger
                  {...aria}
                  ref={setControl("location")}
                  id="listing-location"
                  className={selectTrigger}
                >
                  <SelectValue placeholder="Choose a location…" />
                </SelectTrigger>
                <SelectContent>
                  {LOCATIONS.map((location) => (
                    <SelectItem key={location} value={location}>
                      {location}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
          </FormField>

          <FormField id="listing-employment-type" label="Employment Type" error={errors.employmentType}>
            {(aria) => (
              <Select
                name="employment_type"
                value={details.employmentType}
                onValueChange={(value) => onChange("employmentType", value)}
              >
                <SelectTrigger
                  {...aria}
                  ref={setControl("employmentType")}
                  id="listing-employment-type"
                  className={selectTrigger}
                >
                  <SelectValue placeholder="Choose a type…" />
                </SelectTrigger>
                <SelectContent>
                  {EMPLOYMENT_TYPES.map((type) => (
                    <SelectItem key={type.value} value={type.value}>
                      {type.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
          </FormField>
        </div>

        <FormField
          id="listing-description"
          label="Job Description"
          error={errors.description}
          helper="Name the tools and skills the job needs. Skills are detected from this text in the next step."
          helperAside={
            <p className="ml-auto shrink-0 text-sm text-muted-foreground tabular-nums">
              {formatCount(descriptionCount)} / {formatCount(DESCRIPTION_MAX)}
            </p>
          }
        >
          {(aria) => (
            <Textarea
              {...aria}
              ref={setControl("description")}
              id="listing-description"
              name="description"
              autoComplete="off"
              placeholder="e.g. Build REST APIs with Python and FastAPI…"
              className="h-88"
              value={details.description}
              onChange={(event) => onChange("description", event.target.value)}
            />
          )}
        </FormField>
      </div>

      {detectError && (
        <div className="mt-6">
          <FormAlert message={detectError} />
        </div>
      )}

      <div className="mt-6 flex flex-wrap justify-end gap-3 border-t pt-6">
        <Button asChild variant="outline">
          <Link to="/recruiter/listings">Cancel</Link>
        </Button>
        <LoadingButton type="submit" pending={detecting} pendingLabel="Detecting Skills…">
          <span className="inline-flex items-center gap-2">
            {submitLabel}
            <ArrowRight aria-hidden="true" />
          </span>
        </LoadingButton>
      </div>
    </form>
  );
}

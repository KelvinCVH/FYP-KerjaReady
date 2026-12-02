import { useEffect, useRef, useState } from "react";
import ProfileLoadError from "@/components/profile/ProfileLoadError";
import type { ListingFormData } from "@/hooks/useListingFormData";
import { getApiErrorMessage } from "@/lib/apiClient";
import { detectListingSkills, type ListingInput, type ListingSkill, type Skill } from "@/lib/listingApi";
import { EMPTY_DETAILS, type ListingDetails, type ListingErrors, type ListingField } from "@/lib/listingDetails";
import { employmentTypeLabel } from "@/lib/listingOptions";
import JobDetailsSkeleton from "./JobDetailsSkeleton";
import JobDetailsStep from "./JobDetailsStep";
import ListingStepper, { type ListingStep } from "./ListingStepper";
import RequiredSkillsStep from "./RequiredSkillsStep";

export type ListingFormMode = "create" | "edit";

export type ListingFormInitial = {
  details: ListingDetails;
  skills: ListingSkill[];
  locked: boolean;
};

type ListingFormProps = {
  mode: ListingFormMode;
  data: ListingFormData;
  initial?: ListingFormInitial;
  onSave: (listing: ListingInput) => Promise<void>;
};

const COPY = {
  create: {
    submitLabel: "Detect Skills",
    saveLabel: "Publish Listing",
    savingLabel: "Publishing…",
    saveNote: (role: string) => `Publishing shows this listing to candidates who target ${role}.`,
    noSkills: "Add at least one skill before you publish this listing.",
  },
  edit: {
    submitLabel: "Review Skills",
    saveLabel: "Save Changes",
    savingLabel: "Saving…",
    saveNote: (role: string) => `Candidates who target ${role} see your changes straight away.`,
    noSkills: "Add at least one skill before you save this listing.",
  },
};

export function ListingFormSkeleton() {
  return (
    <>
      <div className="mt-5">
        <ListingStepper step="details" />
      </div>
      <div className="mt-5">
        <JobDetailsSkeleton />
      </div>
    </>
  );
}

export default function ListingForm({ mode, data, initial, onSave }: ListingFormProps) {
  const copy = COPY[mode];
  const locked = initial?.locked ?? false;
  const { roles, retryRoles, companyName, skillList, retrySkillList } = data;

  const [step, setStep] = useState<ListingStep>("details");
  const [details, setDetails] = useState<ListingDetails>(initial?.details ?? EMPTY_DETAILS);
  const [errors, setErrors] = useState<ListingErrors>({});
  const [skills, setSkills] = useState<ListingSkill[]>(initial?.skills ?? []);
  const [detectedFor, setDetectedFor] = useState<string | null>(initial ? initial.details.description.trim() : null);
  const [detectedCount, setDetectedCount] = useState(
    initial ? initial.skills.filter((skill) => skill.line !== null).length : 0,
  );
  const [detecting, setDetecting] = useState(false);
  const [detectError, setDetectError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [noSkillsError, setNoSkillsError] = useState<string | null>(null);

  const detailsHeadingRef = useRef<HTMLHeadingElement>(null);
  const skillsHeadingRef = useRef<HTMLHeadingElement>(null);
  const stepChanged = useRef(false);

  useEffect(() => {
    if (!stepChanged.current) return;
    window.scrollTo({ top: 0 });
    const heading = step === "details" ? detailsHeadingRef.current : skillsHeadingRef.current;
    heading?.focus({ preventScroll: true });
  }, [step]);

  function goTo(next: ListingStep) {
    stepChanged.current = true;
    setStep(next);
  }

  function changeDetail(field: ListingField, value: string) {
    setDetails((current) => ({ ...current, [field]: value }));
    if (errors[field]) setErrors((current) => ({ ...current, [field]: undefined }));
  }

  async function detect() {
    const description = details.description.trim();
    setDetectError(null);
    if (locked || description === detectedFor) {
      goTo("skills");
      return;
    }
    setDetecting(true);
    try {
      const detected = await detectListingSkills(description);
      const detectedIds = new Set(detected.map((skill) => skill.skill_id));
      const added = skills.filter((skill) => skill.line === null && !detectedIds.has(skill.skill_id));
      setSkills([...detected, ...added]);
      setDetectedFor(description);
      setDetectedCount(detected.length);
      setNoSkillsError(null);
      setSaveError(null);
      goTo("skills");
    } catch (error) {
      setDetectError(getApiErrorMessage(error));
    } finally {
      setDetecting(false);
    }
  }

  function addSkill(skill: Skill) {
    setSkills((current) => [...current, { ...skill, line: null }]);
    setNoSkillsError(null);
  }

  function removeSkill(skillId: number) {
    setSkills((current) => current.filter((skill) => skill.skill_id !== skillId));
  }

  async function save() {
    if (saving) return;
    setSaveError(null);
    if (skills.length === 0) {
      setNoSkillsError(copy.noSkills);
      return;
    }
    setSaving(true);
    try {
      await onSave({
        title: details.title.trim(),
        role_id: Number(details.roleId),
        location: details.location,
        employment_type: details.employmentType,
        description: details.description.trim(),
        skill_ids: skills.map((skill) => skill.skill_id),
      });
    } catch (error) {
      setSaveError(getApiErrorMessage(error));
      setSaving(false);
    }
  }

  const roleList = roles.status === "ready" ? roles.data : [];
  const roleTitle = roleList.find((role) => String(role.role_id) === details.roleId)?.title ?? "";
  const summary = [roleTitle, details.location, employmentTypeLabel(details.employmentType), companyName].filter(
    (part): part is string => Boolean(part),
  );

  return (
    <>
      <div className="mt-5">
        <ListingStepper step={step} />
      </div>

      <div className="mt-5">
        {roles.status === "loading" && <JobDetailsSkeleton />}
        {roles.status === "error" && (
          <ProfileLoadError
            status={roles.httpStatus}
            message={roles.httpStatus === 503 ? roles.message : "We couldn’t load the role list. Try again."}
            onRetry={retryRoles}
          />
        )}
        {roles.status === "ready" && step === "details" && (
          <JobDetailsStep
            details={details}
            errors={errors}
            roles={roleList}
            companyName={companyName}
            detecting={detecting}
            detectError={detectError}
            submitLabel={copy.submitLabel}
            headingRef={detailsHeadingRef}
            onChange={changeDetail}
            onErrors={setErrors}
            onDetect={() => void detect()}
          />
        )}
        {roles.status === "ready" && step === "skills" && (
          <RequiredSkillsStep
            title={details.title.trim()}
            summary={summary}
            skills={skills}
            detectedCount={detectedCount}
            skillList={skillList}
            noSkillsError={noSkillsError}
            saveError={saveError}
            saving={saving}
            saveLabel={copy.saveLabel}
            savingLabel={copy.savingLabel}
            saveNote={copy.saveNote(roleTitle)}
            locked={locked}
            headingRef={skillsHeadingRef}
            onAdd={addSkill}
            onRemove={removeSkill}
            onRetrySkillList={retrySkillList}
            onEdit={() => goTo("details")}
            onSave={() => void save()}
          />
        )}
      </div>
    </>
  );
}

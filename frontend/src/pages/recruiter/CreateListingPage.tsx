import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router";
import { ArrowLeft } from "lucide-react";
import { toast } from "sonner";
import JobDetailsSkeleton from "@/components/listing/JobDetailsSkeleton";
import JobDetailsStep from "@/components/listing/JobDetailsStep";
import ListingStepper, { type ListingStep } from "@/components/listing/ListingStepper";
import RequiredSkillsStep from "@/components/listing/RequiredSkillsStep";
import type { ChosenSkill } from "@/components/listing/RequiredSkillRow";
import ProfileLoadError from "@/components/profile/ProfileLoadError";
import { useApiData } from "@/hooks/useApiData";
import { usePageTitle } from "@/hooks/usePageTitle";
import { getApiErrorMessage } from "@/lib/apiClient";
import { createListing, detectListingSkills, getSkills, type Skill } from "@/lib/listingApi";
import { EMPTY_DETAILS, type ListingDetails, type ListingErrors, type ListingField } from "@/lib/listingDetails";
import { employmentTypeLabel } from "@/lib/listingOptions";
import { getRecruiterProfile, getRoles } from "@/lib/profileApi";

const NO_SKILLS_MESSAGE = "Add at least one skill before you publish this listing.";

export default function CreateListingPage() {
  usePageTitle("Create Listing | KerjaReady");

  const navigate = useNavigate();
  const { state: roles, retry: retryRoles } = useApiData(getRoles);
  const { state: profile } = useApiData(getRecruiterProfile);
  const { state: skillList, retry: retrySkillList } = useApiData(getSkills);

  const [step, setStep] = useState<ListingStep>("details");
  const [details, setDetails] = useState<ListingDetails>(EMPTY_DETAILS);
  const [errors, setErrors] = useState<ListingErrors>({});
  const [skills, setSkills] = useState<ChosenSkill[]>([]);
  const [detectedFor, setDetectedFor] = useState<string | null>(null);
  const [detectedCount, setDetectedCount] = useState(0);
  const [detecting, setDetecting] = useState(false);
  const [detectError, setDetectError] = useState<string | null>(null);
  const [publishing, setPublishing] = useState(false);
  const [publishError, setPublishError] = useState<string | null>(null);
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
    if (description === detectedFor) {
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
      setPublishError(null);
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

  async function publish() {
    if (publishing) return;
    setPublishError(null);
    if (skills.length === 0) {
      setNoSkillsError(NO_SKILLS_MESSAGE);
      return;
    }
    setPublishing(true);
    try {
      await createListing({
        title: details.title.trim(),
        role_id: Number(details.roleId),
        location: details.location,
        employment_type: details.employmentType,
        description: details.description.trim(),
        skill_ids: skills.map((skill) => skill.skill_id),
      });
      toast.success("Listing published");
      navigate("/recruiter/listings");
    } catch (error) {
      setPublishError(getApiErrorMessage(error));
      setPublishing(false);
    }
  }

  const roleList = roles.status === "ready" ? roles.data : [];
  const roleTitle = roleList.find((role) => String(role.role_id) === details.roleId)?.title ?? "";
  const companyName =
    profile.status === "loading" ? undefined : profile.status === "ready" ? profile.data.company_name : null;
  const summary = [roleTitle, details.location, employmentTypeLabel(details.employmentType), companyName].filter(
    (part): part is string => Boolean(part),
  );

  return (
    <div className="max-w-3xl">
      <Link
        to="/recruiter/listings"
        className="relative inline-flex items-center gap-1.5 rounded-md text-sm font-medium text-primary outline-none before:absolute before:-inset-x-1 before:-inset-y-3 before:content-[''] hover:text-primary-hover hover:underline underline-offset-4 focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
      >
        <ArrowLeft aria-hidden="true" className="size-4" />
        Listings
      </Link>

      <h1 className="mt-5 text-2xl font-semibold text-balance">Create Listing</h1>
      <p className="mt-2 max-w-[65ch] text-base leading-relaxed text-muted-foreground">
        Describe the job, then confirm the skills it requires before you publish it.
      </p>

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
            roleTitle={roleTitle}
            skills={skills}
            detectedCount={detectedCount}
            skillList={skillList}
            noSkillsError={noSkillsError}
            publishError={publishError}
            publishing={publishing}
            headingRef={skillsHeadingRef}
            onAdd={addSkill}
            onRemove={removeSkill}
            onRetrySkillList={retrySkillList}
            onEdit={() => goTo("details")}
            onPublish={() => void publish()}
          />
        )}
      </div>
    </div>
  );
}

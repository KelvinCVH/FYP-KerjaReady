import { useRef, useState } from "react";
import { flushSync } from "react-dom";
import { Info } from "lucide-react";
import ProfileLoadError from "@/components/profile/ProfileLoadError";
import { useApiData } from "@/hooks/useApiData";
import {
  getLatestResume,
  getResume,
  hasResults,
  type AssessmentState,
  type ResumeAssessment,
} from "@/lib/resumeApi";
import AssessmentProgressCard, { type ResultsLoad } from "./AssessmentProgressCard";
import CurrentResumeBar from "./CurrentResumeBar";
import EarlierAssessmentNotice from "./EarlierAssessmentNotice";
import ResumeNotFound from "./ResumeNotFound";
import ResumePreview from "./ResumePreview";
import ResumeRatings from "./ResumeRatings";
import ResumeSkeleton from "./ResumeSkeleton";
import ResumeUploadCard from "./ResumeUploadCard";

const NO_RATINGS_LATEST = "We couldn’t assess your last resume. Upload it again or try another PDF.";
const NO_RATINGS_EARLIER = "We couldn’t assess this resume. Upload it again or try another PDF.";

type Tracked = { resumeId: number; fileName: string; initial: AssessmentState };

type ResumeAssessmentViewProps = {
  resumeId: number | null;
  earlier: boolean;
  onTrackingStart: (resumeId: number) => void;
  onStatusChange: () => void;
};

export default function ResumeAssessmentView({
  resumeId,
  earlier,
  onTrackingStart,
  onStatusChange,
}: ResumeAssessmentViewProps) {
  const [load] = useState<() => Promise<ResumeAssessment | null>>(() =>
    resumeId === null ? getLatestResume : () => getResume(resumeId),
  );
  const { state: page, retry, setData } = useApiData(load);
  const [replacing, setReplacing] = useState(false);
  const [uploaded, setUploaded] = useState<Tracked | null>(null);
  const [dismissedId, setDismissedId] = useState<number | null>(null);
  const [hasUploaded, setHasUploaded] = useState(false);
  const [uploadCardKey, setUploadCardKey] = useState(0);
  const [resultsLoad, setResultsLoad] = useState<ResultsLoad>("idle");
  const [announcement, setAnnouncement] = useState("");

  const uploadHeadingRef = useRef<HTMLHeadingElement>(null);
  const uploadNewRef = useRef<HTMLButtonElement>(null);
  const cardsRef = useRef<HTMLDivElement>(null);

  const resume = page.status === "ready" ? page.data : null;
  const loadedTracking: Tracked | null =
    resume && resume.status !== "done" && resume.resume_id !== dismissedId
      ? {
          resumeId: resume.resume_id,
          fileName: resume.file_name,
          initial: { status: resume.status, failure_reason: resume.failure_reason },
        }
      : null;
  const tracked = uploaded ?? loadedTracking;
  const notice = earlier && resume && !uploaded ? <EarlierAssessmentNotice uploadedAt={resume.uploaded_at} /> : null;

  function startReplacing() {
    flushSync(() => setReplacing(true));
    uploadHeadingRef.current?.focus();
  }

  function cancelReplacing() {
    flushSync(() => setReplacing(false));
    uploadNewRef.current?.focus();
  }

  function startTracking(newId: number, fileName: string) {
    setUploaded({ resumeId: newId, fileName, initial: { status: "uploaded", failure_reason: null } });
    setHasUploaded(true);
    setResultsLoad("idle");
    setAnnouncement("");
    onTrackingStart(newId);
  }

  async function showResults(doneId: number, retrying = false) {
    setResultsLoad(retrying ? "reloading" : "loading");
    try {
      const done = await getResume(doneId);
      if (!hasResults(done)) throw new Error("No ratings to show");
      const hadFocus = cardsRef.current?.contains(document.activeElement) ?? false;
      flushSync(() => {
        setData(() => done);
        setUploaded(null);
        setReplacing(false);
        setResultsLoad("idle");
        setAnnouncement("Your ratings are ready.");
      });
      if (hadFocus) uploadNewRef.current?.focus();
    } catch {
      setResultsLoad("failed");
    }
  }

  function uploadDifferent() {
    flushSync(() => {
      if (tracked) setDismissedId(tracked.resumeId);
      setUploaded(null);
      setResultsLoad("idle");
      setUploadCardKey((key) => key + 1);
    });
    uploadHeadingRef.current?.focus();
  }

  function renderContent() {
    if (page.status === "loading") return <ResumeSkeleton />;
    if (page.status === "error") {
      if (resumeId !== null && page.httpStatus === 404) return <ResumeNotFound message={page.message} />;
      return <ProfileLoadError status={page.httpStatus} message={page.message} onRetry={retry} />;
    }

    if (hasResults(resume) && !replacing && !uploaded) {
      return (
        <div className="space-y-6">
          {notice}
          <CurrentResumeBar
            fileName={resume.file_name}
            uploadedAt={resume.uploaded_at}
            onUploadNew={startReplacing}
            uploadNewRef={uploadNewRef}
          />
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <ResumeRatings ratings={resume.ratings} />
            <ResumePreview url={resume.view_url} />
          </div>
        </div>
      );
    }

    const showNoRatingsLine = resume?.status === "done" && !hasResults(resume) && !uploaded;
    const canCancel = replacing && !hasUploaded;
    return (
      <div ref={cardsRef} className="space-y-6">
        {notice}
        {showNoRatingsLine && (
          <p className="flex items-start gap-2 text-sm text-muted-foreground">
            <Info aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
            {resumeId === null ? NO_RATINGS_LATEST : NO_RATINGS_EARLIER}
          </p>
        )}
        <ResumeUploadCard
          key={uploadCardKey}
          onCancel={canCancel ? cancelReplacing : undefined}
          headingRef={uploadHeadingRef}
          onUploaded={startTracking}
          existingFileName={uploaded ? undefined : loadedTracking?.fileName}
        />
        {tracked && (
          <AssessmentProgressCard
            key={tracked.resumeId}
            resumeId={tracked.resumeId}
            fileName={tracked.fileName}
            initial={tracked.initial}
            onDone={() => void showResults(tracked.resumeId)}
            onStatusChange={onStatusChange}
            resultsLoad={resultsLoad}
            onOpenResults={() => void showResults(tracked.resumeId, true)}
            onUploadDifferent={uploadDifferent}
          />
        )}
      </div>
    );
  }

  return (
    <>
      <p role="status" className="sr-only">
        {announcement}
      </p>
      {renderContent()}
    </>
  );
}

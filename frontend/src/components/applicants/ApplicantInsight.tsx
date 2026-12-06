import { Fragment, useId, useRef } from "react";
import { CircleAlert, LoaderCircle, PenLine, RefreshCw } from "lucide-react";
import InsightSkillLink from "@/components/applicants/InsightSkillLink";
import LoadingButton from "@/components/LoadingButton";
import { formatDate } from "@/lib/formatDate";
import { insightSegments, modelName, type InsightSkill } from "@/lib/insightText";
import type { ApplicantInsight as Insight } from "@/lib/listingApi";

type ApplicantInsightProps = {
  name: string;
  insight: Insight;
  skillsMatchedAt: string | null;
  pending: boolean;
  error: string | null;
  onStart: () => Promise<boolean>;
  onSelectSkill: (skill: InsightSkill, button: HTMLButtonElement) => void;
};

function Separator() {
  return (
    <>
      <span aria-hidden="true">{" · "}</span>
      <span className="sr-only">, </span>
    </>
  );
}

export default function ApplicantInsight({
  name,
  insight,
  skillsMatchedAt,
  pending,
  error,
  onStart,
  onSelectSkill,
}: ApplicantInsightProps) {
  const headingId = useId();
  const statusRef = useRef<HTMLDivElement>(null);

  async function start() {
    if (await onStart()) statusRef.current?.focus();
  }

  function startButton(label: string, Icon: typeof RefreshCw) {
    return (
      <LoadingButton
        type="button"
        variant="outline"
        size="sm"
        pending={pending}
        pendingLabel="Starting…"
        className="shrink-0"
        onClick={() => void start()}
      >
        <span className="inline-flex items-center gap-2">
          <Icon aria-hidden="true" className="size-4" />
          <span>
            {label}
            <span className="sr-only"> for {name}</span>
          </span>
        </span>
      </LoadingButton>
    );
  }

  return (
    <section aria-labelledby={headingId} className="mt-4 border-t pt-4">
      <div className="flex items-baseline justify-between gap-3">
        <h4 id={headingId} className="text-sm font-semibold">
          AI-Written Insight
        </h4>
        <p className="text-sm text-muted-foreground">Check it against the resume</p>
      </div>

      <div
        ref={statusRef}
        tabIndex={-1}
        className="mt-2 rounded-md outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card"
      >
        {insight.status === "done" && (
          <>
            <p className="text-sm leading-relaxed">
              {insight.sentences.map((sentence, index) => (
                <Fragment key={index}>
                  {index > 0 && " "}
                  {insightSegments(sentence).map((segment, part) =>
                    segment.skill ? (
                      <InsightSkillLink key={part} text={segment.text} skill={segment.skill} onSelect={onSelectSkill} />
                    ) : (
                      <Fragment key={part}>{segment.text}</Fragment>
                    ),
                  )}
                </Fragment>
              ))}
            </p>
            <p className="mt-2 text-sm text-muted-foreground tabular-nums">
              <span translate="no">
                {modelName(insight.model_id)}
                {insight.prompt_version && ` (${insight.prompt_version})`}
              </span>
              {insight.written_at && (
                <>
                  , <time dateTime={insight.written_at}>{formatDate(insight.written_at)}</time>
                </>
              )}
              {skillsMatchedAt && (
                <>
                  <Separator />
                  <span className="whitespace-nowrap">
                    Skills matched <time dateTime={skillsMatchedAt}>{formatDate(skillsMatchedAt)}</time>
                  </span>
                </>
              )}
            </p>
          </>
        )}

        {insight.status === "running" && (
          <p className="flex items-start gap-2 text-sm">
            <LoaderCircle aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-primary motion-safe:animate-spin" />
            Writing the insight… This usually takes under a minute.
          </p>
        )}

        {(insight.status === "failed" || insight.status === "none") && (
          <div className="flex items-center justify-between gap-3">
            {insight.status === "failed" ? (
              <p className="flex items-start gap-2 text-sm">
                <CircleAlert aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-red-700" />
                The insight couldn’t be written.
              </p>
            ) : (
              <p className="text-sm text-muted-foreground">No insight yet.</p>
            )}
            {insight.status === "failed" ? startButton("Try Again", RefreshCw) : startButton("Write Insight", PenLine)}
          </div>
        )}
      </div>

      {error && (
        <p role="alert" className="mt-2 flex items-start gap-2 text-sm text-red-700">
          <CircleAlert aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
          {error}
        </p>
      )}
    </section>
  );
}

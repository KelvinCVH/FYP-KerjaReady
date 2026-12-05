import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { ArrowLeft, CircleCheck, Info } from "lucide-react";
import FieldError from "@/components/auth/FieldError";
import FormAlert from "@/components/auth/FormAlert";
import LoadingButton from "@/components/LoadingButton";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Textarea } from "@/components/ui/textarea";
import { NOTE_MAX, OTHER_REASON, REJECTION_REASONS } from "@/lib/decisionReasons";
import type { Decision } from "@/lib/listingApi";
import { characterCount } from "@/lib/listingDetails";

type DecisionFormProps = {
  kind: "accept" | "reject";
  email: string;
  pending: boolean;
  serverError: string | null;
  onSubmit: (decision: Decision) => void;
  onBack: () => void;
};

type FormErrors = { reason?: string; note?: string };

const reasonCard =
  "flex min-h-11 cursor-pointer items-center gap-3 rounded-lg border px-3 py-2 text-sm leading-snug transition-[background-color,border-color] duration-150 not-has-[[data-state=checked]]:hover:bg-accent has-[[data-state=checked]]:border-primary has-[[data-state=checked]]:bg-primary-subtle has-focus-visible:ring-2 has-focus-visible:ring-ring has-focus-visible:ring-offset-2 has-focus-visible:ring-offset-card has-[[data-disabled]]:cursor-not-allowed";

function checkDecision(kind: DecisionFormProps["kind"], reasonId: number | null, note: string): FormErrors {
  const errors: FormErrors = {};
  if (kind === "reject" && reasonId === null) errors.reason = "Choose a reason for rejecting.";
  if (characterCount(note) > NOTE_MAX) errors.note = `Shorten the note to ${NOTE_MAX} characters or fewer.`;
  else if (kind === "reject" && reasonId === OTHER_REASON && !note) errors.note = "Add a note when the reason is Other.";
  return errors;
}

function stillWrong(shown: FormErrors, now: FormErrors): FormErrors {
  return { reason: shown.reason && now.reason, note: shown.note && now.note };
}

export default function DecisionForm({ kind, email, pending, serverError, onSubmit, onBack }: DecisionFormProps) {
  const id = useId();
  const [reasonId, setReasonId] = useState<number | null>(null);
  const [note, setNote] = useState("");
  const [errors, setErrors] = useState<FormErrors>({});
  const firstReason = useRef<HTMLButtonElement>(null);
  const noteField = useRef<HTMLTextAreaElement>(null);
  const rejecting = kind === "reject";
  const noteRequired = rejecting && reasonId === OTHER_REASON;

  useEffect(() => {
    (rejecting ? firstReason : noteField).current?.focus({ preventScroll: true });
  }, [rejecting]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const trimmed = note.trim();
    const found = checkDecision(kind, reasonId, trimmed);
    setErrors(found);
    if (found.reason) {
      firstReason.current?.focus();
      return;
    }
    if (found.note) {
      noteField.current?.focus();
      return;
    }
    onSubmit(
      rejecting && reasonId !== null
        ? { decision: "rejected", reason_id: reasonId, note: trimmed }
        : { decision: "accepted", note: trimmed },
    );
  }

  const noteHelp = rejecting ? undefined : `${id}-contact`;
  const noteDescribedBy = [errors.note ? `${id}-note-error` : undefined, noteHelp].filter(Boolean).join(" ");

  return (
    <form noValidate onSubmit={submit} aria-labelledby={`${id}-heading`} className="flex flex-col gap-3">
      <h3 id={`${id}-heading`} className="text-base font-semibold text-balance">
        {rejecting ? "Reject This Application" : "Accept This Application"}
      </h3>

      {rejecting && (
        <fieldset className="space-y-2">
          <legend id={`${id}-reason`} className="mb-2 text-sm font-medium">
            Reason
          </legend>
          <RadioGroup
            aria-labelledby={`${id}-reason`}
            aria-describedby={errors.reason ? `${id}-reason-error` : undefined}
            aria-invalid={errors.reason ? true : undefined}
            aria-required
            value={reasonId === null ? "" : String(reasonId)}
            onValueChange={(value) => {
              const chosen = Number(value);
              setReasonId(chosen);
              setErrors((shown) => stillWrong(shown, checkDecision(kind, chosen, note.trim())));
            }}
            disabled={pending}
            className="gap-1.5"
          >
            {REJECTION_REASONS.map((reason, index) => (
              <label key={reason} htmlFor={`${id}-reason-${index}`} className={reasonCard}>
                <RadioGroupItem
                  ref={index === 0 ? firstReason : undefined}
                  id={`${id}-reason-${index}`}
                  value={String(index)}
                  className="focus-visible:ring-0 focus-visible:ring-offset-0"
                />
                <span className="min-w-0 flex-1">{reason}</span>
              </label>
            ))}
          </RadioGroup>
          {errors.reason && <FieldError id={`${id}-reason-error`}>{errors.reason}</FieldError>}
        </fieldset>
      )}

      <div className="space-y-2">
        <Label htmlFor={`${id}-note`}>{noteRequired ? "Note (Required for Other)" : "Note (Optional)"}</Label>
        <Textarea
          ref={noteField}
          id={`${id}-note`}
          name="note"
          autoComplete="off"
          rows={3}
          value={note}
          onChange={(event) => {
            const typed = event.target.value;
            setNote(typed);
            setErrors((shown) => stillWrong(shown, checkDecision(kind, reasonId, typed.trim())));
          }}
          readOnly={pending}
          aria-invalid={errors.note ? true : undefined}
          aria-required={noteRequired || undefined}
          aria-describedby={noteDescribedBy || undefined}
          placeholder={
            rejecting
              ? "e.g. Keep building backend projects and apply again next intake…"
              : "e.g. We will email you to arrange an interview…"
          }
          className="text-sm"
        />
        {errors.note && <FieldError id={`${id}-note-error`}>{errors.note}</FieldError>}
        {noteHelp && (
          <p id={noteHelp} className="text-sm text-muted-foreground">
            Contact the candidate at{" "}
            <span translate="no" className="wrap-anywhere">
              {email}
            </span>{" "}
            for next steps.
          </p>
        )}
      </div>

      <p className="flex gap-2 text-sm text-muted-foreground">
        <Info aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
        <span>
          {rejecting ? "The candidate sees this reason." : "The candidate sees your note."} A decision can’t be changed
          after you send it.
        </span>
      </p>

      {serverError && <FormAlert message={serverError} />}

      <div className="sticky -bottom-6 -mx-6 -mt-3 -mb-6 flex gap-2 bg-card px-6 pt-4 pb-6">
        <Button
          type="button"
          variant="outline"
          aria-disabled={pending || undefined}
          className="shrink-0 aria-disabled:pointer-events-none aria-disabled:opacity-50"
          onClick={() => {
            if (!pending) onBack();
          }}
        >
          <ArrowLeft aria-hidden="true" />
          Back
        </Button>
        <LoadingButton
          type="submit"
          pending={pending}
          pendingLabel={rejecting ? "Rejecting…" : "Accepting…"}
          variant={rejecting ? "destructive" : "default"}
          className="flex-1"
        >
          {rejecting ? (
            "Reject Application"
          ) : (
            <span className="inline-flex items-center gap-2">
              <CircleCheck aria-hidden="true" />
              Accept Application
            </span>
          )}
        </LoadingButton>
      </div>
    </form>
  );
}

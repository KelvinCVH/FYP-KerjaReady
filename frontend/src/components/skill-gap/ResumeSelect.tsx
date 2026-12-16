import { useId } from "react";
import { FileText } from "lucide-react";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { formatDate } from "@/lib/formatDate";
import type { ResumeSummary } from "@/lib/resumeApi";

type ResumeSelectProps = {
  resumes: ResumeSummary[];
  value: number;
  onChange: (resumeId: number) => void;
  labelId: string;
};

const ONLY_ASSESSED = "Only assessed resumes are listed.";

export default function ResumeSelect({ resumes, value, onChange, labelId }: ResumeSelectProps) {
  const triggerId = useId();
  const noteId = useId();
  const selected = resumes.find((resume) => resume.resume_id === value);

  return (
    <>
      <Select value={String(value)} onValueChange={(next) => onChange(Number(next))}>
        <SelectTrigger id={triggerId} aria-labelledby={`${labelId} ${triggerId}`} aria-describedby={noteId}>
          <SelectValue>
            <FileText aria-hidden="true" className="text-primary" />
            <span className="min-w-0 flex-1 truncate text-left">{selected?.file_name ?? "An earlier resume"}</span>
            {selected && (
              <time dateTime={selected.uploaded_at} className="shrink-0 text-muted-foreground tabular-nums">
                {formatDate(selected.uploaded_at)}
              </time>
            )}
          </SelectValue>
        </SelectTrigger>
        <SelectContent footer={ONLY_ASSESSED}>
          {resumes.map((resume, index) => (
            <SelectItem
              key={resume.resume_id}
              value={String(resume.resume_id)}
              description={`${formatDate(resume.uploaded_at)}${index === 0 ? " · Latest" : ""}`}
            >
              {resume.file_name}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <p id={noteId} className="sr-only">
        {ONLY_ASSESSED}
      </p>
    </>
  );
}

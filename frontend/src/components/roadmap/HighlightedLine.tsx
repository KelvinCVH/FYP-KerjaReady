import { Fragment } from "react";
import { cn } from "cn";
import { splitPlaceholders } from "@/lib/roadmapText";

type HighlightedLineProps = {
  text: string;
  className?: string;
};

export default function HighlightedLine({ text, className }: HighlightedLineProps) {
  return (
    <p className={cn("leading-relaxed", className)}>
      {splitPlaceholders(text).map((part, index) =>
        part.placeholder ? (
          <mark key={index} className="rounded-md bg-primary-subtle box-decoration-clone px-1 text-emerald-800">
            {part.text}
          </mark>
        ) : (
          <Fragment key={index}>{part.text}</Fragment>
        ),
      )}
    </p>
  );
}

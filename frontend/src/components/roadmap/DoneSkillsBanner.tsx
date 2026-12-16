import { Link } from "react-router";
import { ArrowRight, CircleCheck } from "lucide-react";
import { doneBannerText } from "@/lib/roadmapText";

export default function DoneSkillsBanner({ names }: { names: string[] }) {
  return (
    <div role="status">
      {names.length > 0 && (
        <div className="flex gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-emerald-800 sm:p-5">
          <CircleCheck aria-hidden="true" className="mt-0.5 size-5 shrink-0" />
          <div className="min-w-0">
            <p className="max-w-[75ch] text-base leading-relaxed break-words">{doneBannerText(names)}</p>
            <Link
              to="/candidate/resume"
              className="relative mt-2 inline-flex items-center gap-1.5 rounded-md font-medium text-primary underline underline-offset-4 outline-none before:absolute before:-inset-x-1 before:-inset-y-3 before:content-[''] hover:text-primary-hover focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-emerald-50"
            >
              Go to Resume
              <ArrowRight aria-hidden="true" className="size-4" />
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}

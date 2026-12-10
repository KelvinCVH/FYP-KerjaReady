import { Link } from "react-router";
import { Target } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { Loaded } from "@/lib/loaded";
import type { CandidateProfile } from "@/lib/profileApi";

const linkStyle = "h-11 px-2 text-primary hover:text-primary-hover focus-visible:ring-offset-card";

export default function TargetRoleBox({ profile }: { profile: Loaded<CandidateProfile> }) {
  const { state, retry } = profile;

  function renderRole() {
    if (state.status === "loading") return <Skeleton aria-hidden="true" className="mt-1 h-5 w-36" />;
    if (state.status === "error") {
      return (
        <p className="text-base font-semibold">
          Couldn’t load<span className="sr-only"> your target role</span>
        </p>
      );
    }
    return (
      <p className="text-base font-semibold break-words">{state.data.target_role?.title ?? "Not chosen yet"}</p>
    );
  }

  return (
    <div className="flex max-w-96 min-w-0 shrink-0 items-center gap-3 rounded-xl border bg-card py-1.5 pr-2 pl-4">
      <Target aria-hidden="true" className="size-5 shrink-0 text-primary" />
      <div className="min-w-0 pr-2">
        <p className="text-sm text-muted-foreground">Target Role</p>
        {renderRole()}
      </div>
      {state.status === "ready" && (
        <Button asChild variant="ghost" className={linkStyle}>
          <Link to="/candidate/profile">
            <span>
              {state.data.target_role ? "Change" : "Choose"}
              <span className="sr-only"> Target Role</span>
            </span>
          </Link>
        </Button>
      )}
      {state.status === "error" && (
        <Button type="button" variant="ghost" className={linkStyle} onClick={retry}>
          <span>
            Try Again<span className="sr-only">: your target role</span>
          </span>
        </Button>
      )}
    </div>
  );
}

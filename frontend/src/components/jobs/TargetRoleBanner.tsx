import { Link } from "react-router";
import { Target } from "lucide-react";

export default function TargetRoleBanner() {
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl border bg-card px-4 py-3">
      <Target aria-hidden="true" className="size-5 shrink-0 text-primary" />
      <p className="min-w-0 flex-1 text-sm">Choose a target role on your Profile to see jobs for that role first.</p>
      <Link
        to="/candidate/profile"
        className="relative rounded-md text-sm font-medium text-primary underline-offset-4 outline-none before:absolute before:-inset-x-1 before:-inset-y-3.5 before:content-[''] hover:text-primary-hover hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card"
      >
        Go to Profile
      </Link>
    </div>
  );
}

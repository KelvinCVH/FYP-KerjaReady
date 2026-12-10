import { Link } from "react-router";
import { FileSearch, Mail, Pencil, Plus, type LucideIcon } from "lucide-react";
import DashboardCard from "@/components/dashboard/DashboardCard";
import { sectionIconTile } from "@/components/profile/styles";

type Feature = { icon: LucideIcon; title: string; text: string; to: string };

const FEATURES: Feature[] = [
  {
    icon: Plus,
    title: "Create Listing",
    text: "Skills are detected from your description for you to check.",
    to: "/recruiter/listings/new",
  },
  {
    icon: Pencil,
    title: "Manage Listings",
    text: "Edit or close listings. Skills lock after the first applicant.",
    to: "/recruiter/listings",
  },
  {
    icon: FileSearch,
    title: "Review Applicants",
    text: "Match score, required skills evidenced, AI-written insight and resume.",
    to: "/recruiter/applications",
  },
  {
    icon: Mail,
    title: "Decide and Notify",
    text: "Accept or reject with a reason. The candidate is emailed.",
    to: "/recruiter/applications",
  },
];

export default function FeatureTiles() {
  return (
    <DashboardCard
      title="What You Can Do"
      description="Everything KerjaReady offers recruiters."
      className="col-span-5"
    >
      <ul className="grid flex-1 grid-cols-2 gap-3">
        {FEATURES.map(({ icon: Icon, title, text, to }) => (
          <li key={title} className="min-w-0">
            <Link
              to={to}
              className="flex h-full flex-col rounded-xl border p-3.5 outline-none transition-colors duration-150 hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card"
            >
              <span className={`${sectionIconTile} bg-primary-subtle text-primary`}>
                <Icon aria-hidden="true" />
              </span>
              <span className="mt-2.5 text-sm font-semibold">{title}</span>
              <span className="mt-1 text-sm leading-relaxed text-muted-foreground">{text}</span>
            </Link>
          </li>
        ))}
      </ul>
    </DashboardCard>
  );
}

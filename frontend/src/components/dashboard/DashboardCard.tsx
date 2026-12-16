import { useId, type ReactNode } from "react";
import { Link } from "react-router";
import { ArrowRight } from "lucide-react";
import { cn } from "cn";
import { profileCard, sectionIconTile } from "@/components/profile/styles";
import { Button } from "@/components/ui/button";

type DashboardCardProps = {
  icon?: ReactNode;
  title: string;
  description: string;
  action?: { label: string; to: string };
  className?: string;
  children: ReactNode;
};

export default function DashboardCard({ icon, title, description, action, className, children }: DashboardCardProps) {
  const headingId = useId();

  return (
    <section aria-labelledby={headingId} className={cn(profileCard, "flex min-w-0 flex-col", className)}>
      <div className="flex items-start gap-3">
        {icon && <div className={cn(sectionIconTile, "bg-primary-subtle text-primary")}>{icon}</div>}
        <div className="min-w-0">
          <h2 id={headingId} className="text-base font-semibold">
            {title}
          </h2>
          <p className="text-sm leading-relaxed text-muted-foreground">{description}</p>
        </div>
      </div>
      <div className="mt-5 flex flex-1 flex-col">{children}</div>
      {action && (
        <div className="mt-5 flex justify-end">
          <Button asChild variant="outline" className="focus-visible:ring-offset-card">
            <Link to={action.to}>
              {action.label}
              <ArrowRight aria-hidden="true" className="size-4" />
            </Link>
          </Button>
        </div>
      )}
    </section>
  );
}

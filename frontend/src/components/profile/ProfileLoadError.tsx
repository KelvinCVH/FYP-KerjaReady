import type { ReactNode } from "react";
import { CircleAlert, Info } from "lucide-react";
import { Button } from "@/components/ui/button";
import { profileCard, sectionIconTile } from "./styles";

type ProfileLoadErrorProps = {
  status: number;
  message: string;
  onRetry?: () => void;
  action?: ReactNode;
};

export default function ProfileLoadError({ status, message, onRetry, action }: ProfileLoadErrorProps) {
  const startingUp = status === 503;

  return (
    <div className={`${profileCard} flex items-start gap-4`}>
      <div className={`${sectionIconTile} ${startingUp ? "bg-muted text-foreground" : "bg-red-50 text-red-700"}`}>
        {startingUp ? <Info aria-hidden="true" /> : <CircleAlert aria-hidden="true" />}
      </div>
      <div className="min-w-0">
        <p role="alert" className="pt-2 text-base font-medium">
          {message}
        </p>
        {action ? (
          <div className="mt-4">{action}</div>
        ) : (
          <Button variant="outline" className="mt-4" onClick={onRetry}>
            Try Again
          </Button>
        )}
      </div>
    </div>
  );
}

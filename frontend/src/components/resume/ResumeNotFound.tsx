import { Link } from "react-router";
import ProfileLoadError from "@/components/profile/ProfileLoadError";
import { Button } from "@/components/ui/button";

const NOT_FOUND_MESSAGE = "We couldn’t find that resume.";

type ResumeNotFoundProps = {
  message?: string;
  latestTo?: string;
};

export default function ResumeNotFound({ message = NOT_FOUND_MESSAGE, latestTo = "/candidate/resume" }: ResumeNotFoundProps) {
  return (
    <ProfileLoadError
      status={404}
      message={message}
      action={
        <Button asChild variant="outline">
          <Link to={latestTo}>View Latest</Link>
        </Button>
      }
    />
  );
}

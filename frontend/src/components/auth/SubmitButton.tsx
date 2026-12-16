import type { ReactNode } from "react";
import { LoaderCircle } from "lucide-react";
import { Button } from "@/components/ui/button";

type SubmitButtonProps = {
  pending: boolean;
  pendingLabel: string;
  children: ReactNode;
};

export default function SubmitButton({ pending, pendingLabel, children }: SubmitButtonProps) {
  return (
    <>
      <span role="status" className="sr-only">
        {pending ? pendingLabel : ""}
      </span>
      <Button type="submit" disabled={pending} className="w-full">
        {pending && <LoaderCircle aria-hidden="true" className="animate-spin" />}
        {children}
      </Button>
    </>
  );
}

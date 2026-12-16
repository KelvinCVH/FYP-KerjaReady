import type { ComponentProps, MouseEvent } from "react";
import { cn } from "cn";
import { LoaderCircle } from "lucide-react";
import { Button } from "@/components/ui/button";

type LoadingButtonProps = ComponentProps<typeof Button> & {
  pending: boolean;
  pendingLabel: string;
};

export default function LoadingButton({
  pending,
  pendingLabel,
  children,
  onClick,
  className,
  ...props
}: LoadingButtonProps) {
  function handleClick(event: MouseEvent<HTMLButtonElement>) {
    if (pending) {
      event.preventDefault();
      return;
    }
    onClick?.(event);
  }

  return (
    <Button
      {...props}
      aria-disabled={pending || undefined}
      onClick={handleClick}
      className={cn(pending && "pointer-events-none", className)}
    >
      <span className="grid">
        <span className={cn("col-start-1 row-start-1", pending && "invisible")}>{children}</span>
        <span
          aria-hidden={!pending}
          className={cn(
            "col-start-1 row-start-1 inline-flex items-center justify-center gap-2",
            !pending && "invisible",
          )}
        >
          <LoaderCircle aria-hidden="true" className="animate-spin" />
          {pendingLabel}
        </span>
      </span>
    </Button>
  );
}

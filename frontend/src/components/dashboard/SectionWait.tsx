import type { ReactNode } from "react";
import { CircleAlert, Info } from "lucide-react";
import { Button } from "@/components/ui/button";
import { retryFailed, type Loaded } from "@/lib/loaded";

type SectionWaitProps = {
  name: string;
  inputs: Loaded<unknown>[];
  skeleton: ReactNode;
};

export default function SectionWait({ name, inputs, skeleton }: SectionWaitProps) {
  let failure: { httpStatus: number; message: string } | null = null;
  for (const { state } of inputs) if (failure === null && state.status === "error") failure = state;

  if (failure === null) return <div aria-hidden="true">{skeleton}</div>;

  const startingUp = failure.httpStatus === 503;
  const Icon = startingUp ? Info : CircleAlert;
  return (
    <div className="flex flex-1 flex-col items-start justify-center rounded-xl bg-background p-5">
      <p className="flex items-center gap-2 text-base font-medium">
        <Icon
          aria-hidden="true"
          className={startingUp ? "size-5 shrink-0 text-muted-foreground" : "size-5 shrink-0 text-red-700"}
        />
        <span>
          Couldn’t load<span className="sr-only"> {name}</span>
        </span>
      </p>
      <p className="mt-1 text-sm text-muted-foreground">
        {startingUp ? failure.message : "Check your connection, then try again."}
      </p>
      <Button type="button" variant="outline" className="mt-4" onClick={() => retryFailed(inputs)}>
        Try Again<span className="sr-only">: {name}</span>
      </Button>
    </div>
  );
}

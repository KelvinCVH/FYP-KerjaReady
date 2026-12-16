import type { ComponentProps } from "react";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

type CodeInputProps = Omit<ComponentProps<"input">, "value" | "onChange"> & {
  value: string;
  onValueChange: (value: string) => void;
};

export default function CodeInput({ value, onValueChange, className, ...props }: CodeInputProps) {
  return (
    <Input
      inputMode="numeric"
      autoComplete="one-time-code"
      spellCheck={false}
      placeholder="000000"
      {...props}
      value={value}
      onChange={(event) => onValueChange(event.target.value.replace(/\s/g, ""))}
      className={cn("text-center font-mono text-lg tracking-[0.4em] tabular-nums", className)}
    />
  );
}

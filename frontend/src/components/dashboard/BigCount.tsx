import { formatCount } from "@/lib/listingDetails";

type BigCountProps = {
  count: number;
  // "of 18"
  total?: number;
  children: string;
};

export default function BigCount({ count, total, children }: BigCountProps) {
  return (
    <p className="text-sm leading-relaxed text-muted-foreground">
      <span className="text-3xl leading-none font-semibold text-foreground">{formatCount(count)}</span>{" "}
      {total !== undefined && <span className="ml-0.5 text-lg font-medium">of {formatCount(total)}</span>}{" "}
      <span className="ml-1">{children}</span>
    </p>
  );
}

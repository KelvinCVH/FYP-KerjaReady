import { cn } from "cn";
import { CHART_TONE, type ChartTone } from "./chartTones";

export function Swatch({ tone }: { tone: ChartTone }) {
  return <span aria-hidden="true" className={cn("size-2.5 shrink-0 rounded-xs", CHART_TONE[tone])} />;
}

export default function ChartLegend({ items }: { items: { label: string; tone: ChartTone }[] }) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm text-muted-foreground">
      {items.map(({ label, tone }) => (
        <li key={label} className="flex items-center gap-1.5">
          <Swatch tone={tone} />
          {label}
        </li>
      ))}
    </ul>
  );
}

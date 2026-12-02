import { Pencil } from "lucide-react";
import { Button } from "@/components/ui/button";

type ListingSummaryCardProps = {
  title: string;
  details: string[];
  onEdit: () => void;
};

export default function ListingSummaryCard({ title, details, onEdit }: ListingSummaryCardProps) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border bg-card px-6 py-4">
      <div className="min-w-0">
        <p className="text-lg font-semibold break-words">{title}</p>
        <p className="mt-0.5 text-sm text-muted-foreground">
          {details.map((detail, index) => (
            <span key={detail}>
              {index > 0 && <span aria-hidden="true"> · </span>}
              <span className="whitespace-nowrap">{detail}</span>
            </span>
          ))}
        </p>
      </div>
      <Button type="button" variant="outline" onClick={onEdit}>
        <Pencil aria-hidden="true" />
        Edit Details
      </Button>
    </div>
  );
}

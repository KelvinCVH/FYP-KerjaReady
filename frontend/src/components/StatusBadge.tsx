import { Badge } from "@/components/ui/badge";
import type { Status } from "@/lib/status";

export default function StatusBadge({ variant, icon: Icon, label }: Status) {
  return (
    <Badge variant={variant}>
      <Icon aria-hidden="true" />
      {label}
    </Badge>
  );
}

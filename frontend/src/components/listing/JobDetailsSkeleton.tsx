import { profileCard } from "@/components/profile/styles";
import { Skeleton } from "@/components/ui/skeleton";

function FieldSkeleton({ tall = false }: { tall?: boolean }) {
  return (
    <div className="space-y-2">
      <Skeleton className="h-4 w-24" />
      <Skeleton className={tall ? "h-88 w-full rounded-lg" : "h-11 w-full rounded-lg"} />
    </div>
  );
}

export default function JobDetailsSkeleton() {
  return (
    <div className={profileCard} aria-hidden="true">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Skeleton className="h-7 w-32" />
        <Skeleton className="h-5 w-56" />
      </div>
      <div className="mt-6 space-y-6">
        <FieldSkeleton />
        <FieldSkeleton />
        <div className="grid gap-6 sm:grid-cols-2">
          <FieldSkeleton />
          <FieldSkeleton />
        </div>
        <FieldSkeleton tall />
      </div>
      <div className="mt-6 flex justify-end gap-3 border-t pt-6">
        <Skeleton className="h-11 w-24 rounded-lg" />
        <Skeleton className="h-11 w-36 rounded-lg" />
      </div>
    </div>
  );
}

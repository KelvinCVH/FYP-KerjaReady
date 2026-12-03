import { Skeleton } from "@/components/ui/skeleton";

export function JobFiltersSkeleton() {
  return (
    <div aria-hidden="true" className="flex flex-wrap items-end gap-x-4 gap-y-3">
      <div className="w-64 space-y-2">
        <Skeleton className="h-4 w-10" />
        <Skeleton className="h-11 w-full rounded-lg" />
      </div>
      <div className="w-56 space-y-2">
        <Skeleton className="h-4 w-16" />
        <Skeleton className="h-11 w-full rounded-lg" />
      </div>
    </div>
  );
}

export function JobListSkeleton() {
  return (
    <div aria-hidden="true" className="space-y-3">
      {[0, 1, 2].map((card) => (
        <div key={card} className="flex gap-4 rounded-xl border bg-card p-4">
          <Skeleton className="size-11 shrink-0 rounded-lg" />
          <div className="min-w-0 flex-1 space-y-2">
            <Skeleton className="h-5 w-4/5" />
            <Skeleton className="h-4 w-3/5" />
            <Skeleton className="h-4 w-2/3" />
            <Skeleton className="h-4 w-1/2" />
          </div>
        </div>
      ))}
    </div>
  );
}

export function JobDetailSkeleton() {
  return (
    <div aria-hidden="true" className="rounded-xl border bg-card p-6">
      <div className="flex items-center gap-4">
        <Skeleton className="size-14 shrink-0 rounded-lg" />
        <div className="min-w-0 flex-1 space-y-2">
          <Skeleton className="h-6 w-2/3" />
          <Skeleton className="h-5 w-1/3" />
        </div>
      </div>
      <div className="mt-5 grid grid-cols-2 gap-x-6 gap-y-4 border-y py-5">
        {[0, 1, 2, 3].map((item) => (
          <div key={item} className="space-y-2">
            <Skeleton className="h-4 w-20" />
            <Skeleton className="h-5 w-32" />
          </div>
        ))}
      </div>
      <Skeleton className="mt-5 h-5 w-36" />
      <div className="mt-3 flex flex-wrap gap-2">
        {["w-16", "w-12", "w-24", "w-14", "w-20", "w-12"].map((width, index) => (
          <Skeleton key={index} className={`h-7 rounded-lg ${width}`} />
        ))}
      </div>
      <Skeleton className="mt-6 h-5 w-32" />
      <div className="mt-3 space-y-2">
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-11/12" />
        <Skeleton className="h-4 w-4/5" />
        <Skeleton className="h-4 w-2/3" />
      </div>
    </div>
  );
}

import { Skeleton } from "@/components/ui/skeleton";

export default function ListingsSkeleton() {
  return (
    <div aria-hidden="true" className="rounded-xl border bg-card">
      <div className="flex items-center justify-between gap-6 border-b px-6 py-4">
        <Skeleton className="h-7 w-40" />
        <Skeleton className="h-5 w-28" />
      </div>
      <div className="divide-y">
        {[0, 1, 2].map((row) => (
          <div key={row} className="flex flex-col gap-3 px-6 py-4 xl:flex-row xl:items-center xl:gap-6">
            <div className="flex min-w-0 flex-1 gap-3">
              <Skeleton className="size-5 shrink-0" />
              <div className="min-w-0 flex-1 space-y-2">
                <Skeleton className="h-5 w-56 max-w-full" />
                <Skeleton className="h-4 w-72 max-w-full" />
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-x-5 gap-y-3 pl-8 xl:flex-nowrap xl:gap-6 xl:pl-0">
              <Skeleton className="h-5 w-32 xl:w-36" />
              <Skeleton className="h-5 w-24 xl:w-28" />
              <Skeleton className="h-6 w-16 rounded-lg xl:w-24" />
              <Skeleton className="h-11 w-44 rounded-lg" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

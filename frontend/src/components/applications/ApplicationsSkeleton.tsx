import { Skeleton } from "@/components/ui/skeleton";

export default function ApplicationsSkeleton() {
  return (
    <div aria-hidden="true" className="rounded-xl border bg-card">
      <div className="flex items-center justify-between gap-6 border-b px-6 py-4">
        <Skeleton className="h-7 w-52" />
        <Skeleton className="h-5 w-64" />
      </div>
      <div className="divide-y">
        {[0, 1, 2].map((row) => (
          <div key={row} className="flex gap-4 px-6 py-5">
            <Skeleton className="size-11 shrink-0 rounded-lg" />
            <div className="flex min-w-0 flex-1 items-start justify-between gap-6">
              <div className="min-w-0 flex-1 space-y-2">
                <Skeleton className="h-5 w-64 max-w-full" />
                <Skeleton className="h-4 w-72 max-w-full" />
                <Skeleton className="h-4 w-80 max-w-full" />
              </div>
              <div className="flex shrink-0 flex-col items-end gap-2">
                <Skeleton className="h-6 w-24 rounded-lg" />
                <Skeleton className="h-11 w-56 rounded-lg" />
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

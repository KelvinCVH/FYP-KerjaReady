import { Skeleton } from "@/components/ui/skeleton";

function HeaderSkeleton() {
  return (
    <div className="flex items-center gap-6 rounded-xl border bg-card px-5 py-4">
      <div className="flex min-w-0 flex-1 gap-3">
        <Skeleton className="mt-1 size-5 shrink-0" />
        <div className="min-w-0 flex-1 space-y-2">
          <Skeleton className="h-6 w-56 max-w-full" />
          <Skeleton className="h-4 w-80 max-w-full" />
        </div>
      </div>
      <div className="flex shrink-0 items-center gap-4">
        <Skeleton className="h-5 w-24" />
        <Skeleton className="h-5 w-20" />
        <Skeleton className="h-6 w-16 rounded-lg" />
      </div>
    </div>
  );
}

function CardSkeleton() {
  return (
    <div className="flex min-h-75 flex-col rounded-xl border bg-card p-5">
      <div className="flex gap-3">
        <Skeleton className="size-10 shrink-0 rounded-full" />
        <div className="min-w-0 flex-1 space-y-2">
          <Skeleton className="h-5 w-44 max-w-full" />
          <Skeleton className="h-4 w-52 max-w-full" />
          <Skeleton className="h-4 w-36 max-w-full" />
        </div>
      </div>
      <Skeleton className="mt-3 h-11 rounded-lg" />
      <Skeleton className="mt-4 h-4 w-full" />
      <Skeleton className="mt-2 h-1.5 w-full" />
      <Skeleton className="mt-2 h-4 w-48 max-w-full" />
      <div className="mt-4 space-y-2 border-t pt-4">
        <div className="flex justify-between gap-3">
          <Skeleton className="h-4 w-32" />
          <Skeleton className="h-4 w-40" />
        </div>
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-3/4" />
        <Skeleton className="h-4 w-64 max-w-full" />
      </div>
      <div className="mt-auto pt-4">
        <Skeleton className="h-11 rounded-lg" />
      </div>
    </div>
  );
}

export default function ApplicantsSkeleton() {
  return (
    <div aria-hidden="true" className="space-y-4">
      <div>
        <HeaderSkeleton />
        <div className="grid grid-cols-2 gap-3 pt-3 pl-7">
          <CardSkeleton />
          <CardSkeleton />
        </div>
      </div>
      <HeaderSkeleton />
    </div>
  );
}

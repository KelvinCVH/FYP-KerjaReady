import { CircleAlert, CircleCheck, Info, LoaderCircle, TriangleAlert } from "lucide-react"
import { Toaster as Sonner, type ToasterProps } from "sonner"

function Toaster(props: ToasterProps) {
  return (
    <Sonner
      theme="light"
      position="bottom-right"
      icons={{
        success: <CircleCheck aria-hidden="true" className="size-5 text-emerald-700" />,
        info: <Info aria-hidden="true" className="size-5 text-foreground" />,
        warning: <TriangleAlert aria-hidden="true" className="size-5 text-amber-800" />,
        error: <CircleAlert aria-hidden="true" className="size-5 text-red-700" />,
        loading: <LoaderCircle aria-hidden="true" className="size-5 motion-safe:animate-spin" />,
      }}
      toastOptions={{
        unstyled: true,
        classNames: {
          toast:
            "flex w-full items-center gap-3 rounded-xl border bg-popover p-4 font-sans text-base text-popover-foreground shadow-lg shadow-foreground/10",
          title: "font-medium",
          description: "text-sm text-muted-foreground",
          icon: "flex shrink-0",
        },
      }}
      {...props}
    />
  )
}

export { Toaster }

import { cn } from "@/lib/cn"

/** Accessible loading indicator used while data is being fetched. */
export function Spinner({ className }: { className?: string }) {
  return (
    <span
      role="status"
      aria-label="Loading"
      className={cn(
        "inline-block size-5 animate-spin rounded-full border-2 border-slate-300 border-t-slate-900",
        className,
      )}
    />
  )
}

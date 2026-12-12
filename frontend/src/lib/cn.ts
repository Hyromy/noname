type ClassValue = string | false | null | undefined

/**
 * Joins conditional class names into a single string.
 *
 * Falsy values are dropped, which lets components toggle Tailwind classes
 * inline without template-string noise:
 *
 * ```tsx
 * cn("px-4", isActive && "bg-slate-900", className)
 * ```
 */
export function cn(...classes: ClassValue[]): string {
  return classes.filter(Boolean).join(" ")
}

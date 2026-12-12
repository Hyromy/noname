import type { ReactNode } from "react"

interface ProjectsCardProps {
  title: string
  children?: ReactNode
}

/** Presentational card for the projects module. */
export function ProjectsCard({ title, children }: ProjectsCardProps) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-5">
      <p className="text-sm text-slate-500">{title}</p>
      {children}
    </div>
  )
}

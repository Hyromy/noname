import type { ReactNode } from "react"

interface DashboardCardProps {
  title: string
  children?: ReactNode
}

/** Presentational card for the dashboard module. */
export function DashboardCard({ title, children }: DashboardCardProps) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-5">
      <p className="text-sm text-slate-500">{title}</p>
      {children}
    </div>
  )
}

import { Link } from "react-router"

import { PageHeader } from "@/components/ui/PageHeader"
import { paths } from "@/routes/paths"

import { DashboardCard } from "../components/DashboardCard"

export function Component() {
  return (
    <>
      <PageHeader title="Dashboard" description="Resumen general del sistema" />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Link to={paths.dashboard.projects.root}>
          <DashboardCard title="Proyectos">
            <p className="mt-2 text-2xl font-semibold text-slate-900">—</p>
          </DashboardCard>
        </Link>
      </div>
    </>
  )
}

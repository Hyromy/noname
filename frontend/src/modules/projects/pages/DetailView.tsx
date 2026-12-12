import { Link, useParams } from "react-router"

import { PageHeader } from "@/components/ui/PageHeader"
import { paths } from "@/routes/paths"

export function Component() {
  const { id } = useParams<{ id: string }>()

  return (
    <>
      <PageHeader title={`Proyecto #${id}`} description="Detalle del proyecto" />
      <Link className="text-sm text-slate-600 underline" to={paths.dashboard.projects.root}>
        Volver a proyectos
      </Link>
    </>
  )
}

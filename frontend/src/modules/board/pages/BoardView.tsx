import { Link, useParams } from "react-router"

import { PageHeader } from "@/components/ui/PageHeader"
import { paths } from "@/routes/paths"

export function Component() {
  const { keyCode } = useParams<{ keyCode: string }>()

  return (
    <div className="min-h-screen bg-slate-50 p-8">
      <PageHeader title="Tablero" description={`Acceso por código: ${keyCode}`} />
      <Link className="text-sm text-slate-600 underline" to={paths.root}>
        Ir al inicio de sesión
      </Link>
    </div>
  )
}

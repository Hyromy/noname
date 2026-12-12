import { Link } from "react-router"

import { Button } from "@/components/ui/Button"
import { paths } from "@/routes/paths"

/** Fallback page for unmatched routes. */
export function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-slate-50 p-8 text-center">
      <h1 className="text-2xl font-semibold text-slate-900">Página no encontrada</h1>
      <p className="text-sm text-slate-500">La ruta que buscas no existe.</p>
      <Link to={paths.root}>
        <Button>Volver al inicio</Button>
      </Link>
    </div>
  )
}

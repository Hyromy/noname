import { isRouteErrorResponse, Link, useRouteError } from "react-router"

import { Button } from "@/components/ui/Button"
import { paths } from "@/routes/paths"

/** Router-level error boundary rendered by `errorElement`. */
export function RouteError() {
  const error = useRouteError()

  const message = isRouteErrorResponse(error)
    ? `${error.status} ${error.statusText}`
    : error instanceof Error
      ? error.message
      : "Error inesperado"

  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-slate-50 p-8 text-center">
      <h1 className="text-2xl font-semibold text-slate-900">Algo salió mal</h1>
      <p className="max-w-md text-sm text-slate-500">{message}</p>
      <Link to={paths.root}>
        <Button>Volver al inicio</Button>
      </Link>
    </div>
  )
}

import { useState, type FormEvent } from "react"
import { Link } from "react-router"

import { Button } from "@/components/ui/Button"
import { paths } from "@/routes/paths"

const inputClass =
  "w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 outline-none transition-colors focus:border-slate-900"

export function Component() {
  const [email, setEmail] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [isSent, setIsSent] = useState(false)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!email.trim()) {
      setError("Ingresa tu correo electrónico.")
      return
    }

    // TODO: replace with `api.requestPasswordReset({ email })` once the backend
    // exposes the endpoint. The response is intentionally generic so the UI
    // never reveals whether the address is registered.
    setError(null)
    setIsSent(true)
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
      <div className="w-full max-w-sm rounded-xl border border-slate-200 bg-white p-8 shadow-sm">
        <h1 className="text-xl font-semibold text-slate-900">Recuperar contraseña</h1>
        <p className="mt-1 text-sm text-slate-500">
          Te enviaremos un enlace para restablecerla.
        </p>

        {isSent ? (
          <div className="mt-6 flex flex-col gap-4">
            <p className="rounded-md bg-slate-50 px-3 py-2 text-sm text-slate-600">
              Si el correo está registrado, recibirás un enlace en unos minutos.
            </p>
            <Link to={paths.root} className="text-center text-sm text-slate-600 underline">
              Volver al inicio de sesión
            </Link>
          </div>
        ) : (
          <form className="mt-6 flex flex-col gap-4" onSubmit={handleSubmit} noValidate>
            <div className="flex flex-col gap-1.5">
              <label htmlFor="email" className="text-sm font-medium text-slate-700">
                Correo electrónico
              </label>
              <input
                id="email"
                name="email"
                type="email"
                autoComplete="email"
                className={inputClass}
                value={email}
                onChange={(event) => setEmail(event.target.value)}
              />
            </div>

            {error && <p className="text-sm text-red-600">{error}</p>}

            <Button type="submit" className="mt-2 w-full">
              Enviar enlace
            </Button>

            <Link to={paths.root} className="text-center text-sm text-slate-600 underline">
              Volver al inicio de sesión
            </Link>
          </form>
        )}
      </div>
    </div>
  )
}

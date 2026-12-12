import { useState, type FormEvent } from "react"
import { Link, useNavigate } from "react-router"

import { Button } from "@/components/ui/Button"
import { paths } from "@/routes/paths"

const inputClass =
  "w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 outline-none transition-colors focus:border-slate-900"

export function Component() {
  const navigate = useNavigate()
  const [username, setUsername] = useState("")
  const [password, setPassword] = useState("")
  const [error, setError] = useState<string | null>(null)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!username.trim() || !password) {
      setError("Ingresa tu usuario y contraseña.")
      return
    }

    // TODO: replace with `api.login({ username, password })` once the backend
    // exposes the auth endpoint, then store the session before navigating.
    navigate(paths.dashboard.root, { replace: true })
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
      <div className="w-full max-w-sm rounded-xl border border-slate-200 bg-white p-8 shadow-sm">
        <h1 className="text-xl font-semibold text-slate-900">Noname</h1>
        <p className="mt-1 text-sm text-slate-500">Inicia sesión para continuar</p>

        <form className="mt-6 flex flex-col gap-4" onSubmit={handleSubmit} noValidate>
          <div className="flex flex-col gap-1.5">
            <label htmlFor="username" className="text-sm font-medium text-slate-700">
              Usuario
            </label>
            <input
              id="username"
              name="username"
              type="text"
              autoComplete="username"
              className={inputClass}
              value={username}
              onChange={(event) => setUsername(event.target.value)}
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <label htmlFor="password" className="text-sm font-medium text-slate-700">
              Contraseña
            </label>
            <input
              id="password"
              name="password"
              type="password"
              autoComplete="current-password"
              className={inputClass}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </div>

          {error && <p className="text-sm text-red-600">{error}</p>}

          <Button type="submit" className="mt-2 w-full">
            Entrar
          </Button>
        </form>

        <Link
          to={paths.forgotPassword}
          className="mt-4 block text-center text-sm text-slate-600 underline"
        >
          ¿Olvidaste tu contraseña?
        </Link>

        <p className="mt-6 text-center text-xs text-slate-400">
          Autenticación pendiente de backend
        </p>
      </div>
    </div>
  )
}

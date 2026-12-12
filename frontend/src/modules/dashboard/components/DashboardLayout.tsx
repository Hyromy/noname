import { Link, NavLink, Outlet } from "react-router"

import { cn } from "@/lib/cn"
import { paths } from "@/routes/paths"

const navigation: { to: string; label: string; end?: boolean }[] = [
  { to: paths.dashboard.root, label: "Dashboard", end: true },
  { to: paths.dashboard.projects.root, label: "Proyectos" },
]

/** Dashboard shell: sidebar navigation plus the routed page outlet. */
export function DashboardLayout() {
  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      <aside className="flex w-56 shrink-0 flex-col border-r border-slate-200 bg-white">
        <div className="px-5 py-4 text-lg font-semibold">Noname</div>
        <nav className="flex flex-1 flex-col gap-1 px-3">
          {navigation.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                cn(
                  "rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-slate-900 text-white"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900",
                )
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <Link
          to={paths.root}
          className="border-t border-slate-200 px-5 py-3 text-sm text-slate-500 hover:text-slate-900"
        >
          Cerrar sesión
        </Link>
      </aside>
      <main className="flex-1 p-8">
        <Outlet />
      </main>
    </div>
  )
}

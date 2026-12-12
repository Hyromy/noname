import type { RouteObject } from "react-router"

import { paths } from "@/routes/paths"

/** Routes nested under the dashboard shell. */
export const projectsRoutes: RouteObject[] = [
  {
    path: paths.dashboard.projects.root,
    lazy: () => import("./pages/MainView"),
  },
  {
    path: `${paths.dashboard.projects.root}/:id`,
    lazy: () => import("./pages/DetailView"),
  },
]

import { createBrowserRouter } from "react-router"

import { authRoutes } from "@/modules/auth/routes"
import { boardRoutes } from "@/modules/board/routes"
import { DashboardLayout } from "@/modules/dashboard/components/DashboardLayout"
import { projectsRoutes } from "@/modules/projects/routes"

import { RouteError } from "./error"
import { NotFound } from "./not-found"
import { paths } from "./paths"

export const router = createBrowserRouter([
  ...authRoutes,
  ...boardRoutes,
  {
    path: paths.dashboard.root,
    element: <DashboardLayout />,
    errorElement: <RouteError />,
    children: [
      {
        index: true,
        lazy: () => import("@/modules/dashboard/pages/MainView"),
      },
      ...projectsRoutes,
      {
        path: "*",
        element: <NotFound />,
      },
    ],
  },
])

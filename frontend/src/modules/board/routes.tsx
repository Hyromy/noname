import type { RouteObject } from "react-router"

import { RouteError } from "@/routes/error"
import { paths } from "@/routes/paths"

/** Public board view reached by its key code. */
export const boardRoutes: RouteObject[] = [
  {
    path: `${paths.boards.root}/:keyCode`,
    lazy: () => import("./pages/BoardView"),
    errorElement: <RouteError />,
  },
]

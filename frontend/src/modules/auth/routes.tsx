import type { RouteObject } from "react-router"

import { RouteError } from "@/routes/error"
import { paths } from "@/routes/paths"

/** Public routes rendered outside the app shell. */
export const authRoutes: RouteObject[] = [
  {
    path: paths.root,
    lazy: () => import("./pages/LoginView"),
    errorElement: <RouteError />,
  },
  {
    path: paths.forgotPassword,
    lazy: () => import("./pages/ForgotPasswordView"),
    errorElement: <RouteError />,
  },
]

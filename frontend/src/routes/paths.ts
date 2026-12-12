type PathNodeFn = (arg: never) => string

interface PathNode {
  root: string
  [key: string]: string | PathNodeFn | PathNode
}

/**
 * Single source of truth for the app's URLs.
 *
 * Use these constants instead of hardcoding strings in `<Link>`, `NavLink` or
 * `navigate()`. Renaming a route means editing this file only.
 *
 * `root` is the login screen. Everything under `dashboard` renders inside the
 * dashboard shell; `board` is a public view reached by its key code.
 */
export const paths = {
  root: "/",
  forgotPassword: "/forgot-password",
  dashboard: {
    root: "/dashboard",
    projects: {
      root: "/dashboard/projects",
      id: (id: number) => `/dashboard/projects/${id}`,
    },
  },
  boards: {
    root: "/boards",
    keyCode: (keyCode: string) => `/boards/${keyCode}`,
  },
} as const satisfies PathNode

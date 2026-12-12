import type { ReactNode } from "react"

interface AppProvidersProps {
  children: ReactNode
}

/** Single entry point for global React contexts (auth, theme, etc.). */
export function AppProviders({ children }: AppProvidersProps) {
  return <>{children}</>
}

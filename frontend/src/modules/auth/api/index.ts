import { http } from "@/lib/http"

export interface Credentials {
  username: string
  password: string
}

export interface Session {
  id: number
  username: string
}

export interface PasswordResetRequest {
  email: string
}

/**
 * Authentication calls.
 *
 * `login` is ready but not wired: the backend does not expose an auth endpoint
 * yet. Once it does, call it from `LoginView` instead of navigating directly.
 */
export const api = {
  login: (credentials: Credentials) => http.post<Session>("/auth/login/", credentials),

  requestPasswordReset: (payload: PasswordResetRequest) =>
    http.post<void>("/auth/password-reset/", payload),
}

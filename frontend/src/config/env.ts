/**
 * Runtime configuration read from Vite environment variables.
 *
 * Vite only exposes variables prefixed with `VITE_` and only from `.env` files
 * located in the frontend root (or the directory passed to `vite --mode`).
 * It never reads the repository root `.env`, so frontend values must live in
 * `frontend/.env` (see `frontend/.env.example`).
 */
const apiUrl = import.meta.env.VITE_API_URL

if (!apiUrl) {
  throw new Error("Missing VITE_API_URL environment variable")
}

export const env = {
  apiUrl: apiUrl.replace(/\/+$/, ""),
} as const

import { env } from "@/config/env"

/**
 * Error thrown for any non-2xx response.
 *
 * `status` is the HTTP status and `body` the parsed payload (JSON or text),
 * so callers can branch on 401/403/404 without re-reading the response.
 */
export class ApiError extends Error {
  readonly status: number
  readonly body: unknown

  constructor(status: number, body: unknown) {
    super(`Request failed with status ${status}`)
    this.name = "ApiError"
    this.status = status
    this.body = body
  }
}

type RequestOptions = Omit<RequestInit, "body"> & {
  body?: unknown
  query?: Record<string, string | number | boolean | undefined>
}

function buildUrl(path: string, query?: RequestOptions["query"]): string {
  const url = new URL(`${env.apiUrl}${path.startsWith("/") ? path : `/${path}`}`)

  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined) {
      url.searchParams.set(key, String(value))
    }
  }

  return url.toString()
}

async function parseBody(response: Response): Promise<unknown> {
  if (response.status == 204) {
    return undefined
  }

  const contentType = response.headers.get("content-type") ?? ""
  return contentType.includes("application/json") ? response.json() : response.text()
}

/**
 * Performs a JSON `fetch` against the API and returns the parsed body.
 *
 * - Prefixes `path` with `env.apiUrl` and serializes `query` into the URL.
 * - Sends `credentials: "include"` so Django session cookies travel along.
 * - Throws `ApiError` on non-2xx responses; returns `undefined` on 204.
 */
export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, query, headers, ...init } = options

  const response = await fetch(buildUrl(path, query), {
    ...init,
    credentials: "include",
    headers: {
      Accept: "application/json",
      ...(body !== undefined && { "Content-Type": "application/json" }),
      ...headers,
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  })

  const payload = await parseBody(response)

  if (!response.ok) {
    throw new ApiError(response.status, payload)
  }

  return payload as T
}

/** Thin typed wrapper over `request` with one method per HTTP verb. */
export const http = {
  get: <T>(path: string, options?: RequestOptions) =>
    request<T>(path, { ...options, method: "GET" }),

  post: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>(path, { ...options, method: "POST", body }),

  put: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>(path, { ...options, method: "PUT", body }),

  patch: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>(path, { ...options, method: "PATCH", body }),

  delete: <T>(path: string, options?: RequestOptions) =>
    request<T>(path, { ...options, method: "DELETE" }),
}

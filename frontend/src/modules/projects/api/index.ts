import { http } from "@/lib/http"
import type { Paginated } from "@/types/api"

export interface Projects {
  id: number
  name: string
}

/** REST calls for the projects service. */
export const api = {
  getAll: () => http.get<Paginated<Projects>>("/projects/"),
  get: (id: number) => http.get<Projects>(`/projects/${id}/`),
}

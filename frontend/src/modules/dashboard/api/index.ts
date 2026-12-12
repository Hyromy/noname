import { http } from "@/lib/http"
import type { Paginated } from "@/types/api"

export interface Dashboard {
  id: number
  name: string
}

/** REST calls for the dashboard service. */
export const api = {
  getAll: () => http.get<Paginated<Dashboard>>("/dashboard/"),
  get: (id: number) => http.get<Dashboard>(`/dashboard/${id}/`),
}

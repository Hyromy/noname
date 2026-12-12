/** Shape of a Django REST Framework paginated list response. */
export interface Paginated<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

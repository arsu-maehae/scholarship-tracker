// Requests to the tracker API. The backend only accepts changes that come from the
// local app's origin and carry this header (see local_only in backend/tracker.py).
export async function api<T>(url: string, method = 'GET', body?: unknown): Promise<T> {
  const response = await fetch(url, {
    method,
    headers: method === 'GET' ? {} : { 'Content-Type': 'application/json', 'X-Requested-With': 'ScholarshipTracker' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) {
    const detail = (await response.json().catch(() => ({}))).detail
    const message = typeof detail === 'string' ? detail : detail?.message || `Request failed (${response.status})`
    const error = new Error(message) as Error & { existingId?: number }
    error.existingId = detail?.existing_id
    throw error
  }
  return response.json() as Promise<T>
}

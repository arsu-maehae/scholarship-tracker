// Every record that matches a query. The catalogue is small, so the screens load it
// all and order it themselves.
import type { Scholarship } from './catalogueData'
import { apiFetch, serverHint } from './config'

export async function loadScholarships(query: string, signal: AbortSignal) {
  const items: Scholarship[] = []
  for (;;) {
    const params = new URLSearchParams(query)
    params.set('limit', '100')
    params.set('offset', String(items.length))
    const response = await apiFetch(`/api/scholarships?${params}`, signal)
    if (!response.ok) throw new Error(`Request failed (${response.status}). ${serverHint}`)
    const page = await response.json() as { total: number; items: Scholarship[] }
    if (!Array.isArray(page.items) || typeof page.total !== 'number') throw new Error('Unexpected API response.')
    items.push(...page.items)
    if (page.items.length === 0 || items.length >= page.total) return items
  }
}

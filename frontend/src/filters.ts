// The result filters, and how they travel: in the page address (so a filtered view
// can be shared) and to the API. "Open now" is the one filter applied in the browser.
export type Filters = {
  q: string; degree: string; field: string; funding: string; country: string; scheme: string; year: string
  openNow: boolean; closing60: boolean; thai: boolean; unstated: boolean; possibleFields: boolean; hidePast: boolean
}

export const noFilters: Filters = {
  q: '', degree: '', field: '', funding: '', country: '', scheme: '', year: '',
  openNow: false, closing60: false, thai: false, unstated: false, possibleFields: true, hidePast: false,
}

export const degreeValues = ['bachelor', 'master', 'phd', 'master_phd']
export const fundingValues = ['full', 'tuition_only', 'partial', 'unknown']
const validYear = (value: string) => /^\d{4}$/.test(value) && Number(value) >= 1900 && Number(value) <= 2200

/** An address someone typed or shared. A value the API would refuse is ignored. */
export function readFilters(search: string): Filters {
  const params = new URLSearchParams(search)
  const text = (key: string, limit: number) => (params.get(key) ?? '').replaceAll('\0', '').slice(0, limit)
  const oneOf = (key: string, allowed: string[]) => allowed.includes(text(key, 20)) ? text(key, 20) : ''
  const on = (key: string) => params.get(key) === '1'
  // Read in full: cutting a wrong value short could turn it into a valid one.
  const country = text('country', 20).toUpperCase()
  const year = text('year', 20)
  return {
    q: text('q', 200), degree: oneOf('degree', degreeValues), funding: oneOf('funding', fundingValues),
    field: text('field', 100).trim().toLowerCase(), country: /^[A-Z]{2}$/.test(country) ? country : '',
    scheme: text('scheme', 100).trim().toLowerCase(), year: validYear(year) ? year : '',
    openNow: on('open'), closing60: params.get('closing') === '60', thai: on('thai'), unstated: on('unstated'),
    possibleFields: !on('exact'), hidePast: on('hidepast'),
  }
}

/** The part of the address after "?", including it, or an empty string. */
export function writeFilters(filters: Filters) {
  const params = new URLSearchParams()
  const set = (key: string, value: string | false) => { if (value) params.set(key, value) }
  set('q', filters.q.trim())
  set('open', filters.openNow && '1')
  set('closing', filters.closing60 && '60')
  set('funding', filters.funding)
  set('thai', filters.thai && '1')
  set('unstated', filters.thai && filters.unstated && '1')
  set('degree', filters.degree)
  set('field', filters.field)
  set('exact', !!filters.field && !filters.possibleFields && '1')
  set('country', filters.country)
  set('scheme', filters.scheme)
  set('year', validYear(filters.year) && filters.year)
  set('hidepast', filters.hidePast && '1')
  const search = params.toString()
  return search ? `?${search}` : ''
}

/** What the server filters on. */
export function apiQuery(filters: Filters) {
  const params = new URLSearchParams()
  const set = (key: string, value: string | false) => { if (value) params.set(key, value) }
  set('q', filters.q.trim())
  set('country', filters.country)
  set('degree', filters.degree)
  set('field', filters.field)
  set('include_unknown_fields', !!filters.field && filters.possibleFields && 'true')
  set('open_to_thai', filters.thai && 'true')
  set('include_unstated_eligibility', filters.thai && filters.unstated && 'true')
  set('funding', filters.funding)
  set('scheme', filters.scheme)
  set('intake_year', validYear(filters.year) && filters.year)
  set('closing_within_days', filters.closing60 && '60')
  set('hide_past_deadlines', filters.hidePast && 'true')
  return params.toString()
}

/** How many choices inside "More filters" are in use, so a closed panel can say so. */
export const moreCount = (filters: Filters) => [
  filters.country, filters.scheme, validYear(filters.year), filters.hidePast,
  filters.degree === 'bachelor' || filters.degree === 'master_phd',
  filters.funding !== '' && filters.funding !== 'full',
  filters.thai && filters.unstated, filters.field !== '' && !filters.possibleFields,
].filter(Boolean).length

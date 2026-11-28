// The detail view lives in the URL hash (#/scholarships/12), so it can be
// bookmarked and the Back button returns to the results. No router library.
import { useSyncExternalStore } from 'react'

function subscribe(onChange: () => void) {
  window.addEventListener('hashchange', onChange)
  return () => window.removeEventListener('hashchange', onChange)
}
const currentId = () => /^#\/scholarships\/(.*)$/.exec(window.location.hash)?.[1] ?? null

/** The text after #/scholarships/, or null when the results should show. */
export const useDetailId = () => useSyncExternalStore(subscribe, currentId)
export const detailHash = (id: number) => `#/scholarships/${id}`
export const resultsHash = '#/'

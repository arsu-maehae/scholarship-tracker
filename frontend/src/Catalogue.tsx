import { useEffect, useImperativeHandle, useLayoutEffect, useRef, useState } from 'react'
import type { MouseEvent, Ref } from 'react'
import { TrackerStar } from './AddToTracker'
import type { TrackerState, TrackerStates } from './AddToTracker'
import { bangkokToday, bestFirst, statusOf } from './catalogueData'
import type { Scholarship } from './catalogueData'
import { apiFetch, isPublic, serverHint } from './config'
import { resultsHash, useDetailId } from './detailRoute'
import FilterBar from './FilterBar'
import type { Scheme } from './FilterBar'
import { apiQuery, noFilters, readFilters, writeFilters } from './filters'
import type { Filters } from './filters'
import { loadScholarships } from './loadScholarships'
import { SaveStar } from './SaveToList'
import ScholarshipCard from './ScholarshipCard'
import ScholarshipDetail from './ScholarshipDetail'
import WakingNotice from './WakingNotice'
import './catalogue.css'
import './mylist.css'

type Results = { query: string; attempt: number } & ({ status: 'error'; message: string } | { status: 'ready'; items: Scholarship[] })
const SHOWN_AT_FIRST = 50

async function getJson<T>(url: string, signal: AbortSignal): Promise<T> {
  const response = await apiFetch(url, signal)
  if (!response.ok) throw new Error(`Request failed (${response.status}). ${serverHint}`)
  return response.json() as Promise<T>
}

export type CatalogueHandle = { showResults: () => void }
type Props = { ref: Ref<CatalogueHandle>; onShowTracker: (applicationId?: number) => void }

export default function Catalogue({ ref, onShowTracker }: Props) {
  const [filters, setFilters] = useState<Filters>(() => readFilters(window.location.search))
  const [shown, setShown] = useState(SHOWN_AT_FIRST)
  const [attempt, setAttempt] = useState(0)
  const [schemes, setSchemes] = useState<Scheme[]>([])
  const [schemesFailed, setSchemesFailed] = useState(false)
  const [fields, setFields] = useState<string[]>([])
  const [fieldsStatus, setFieldsStatus] = useState<'loading' | 'ready' | 'error'>('loading')
  const [results, setResults] = useState<Results | null>(null)
  const query = apiQuery(filters)
  const loading = results === null || results.query !== query || results.attempt !== attempt
  const wait = useRef(0) // typing waits a moment before searching; everything else is immediate
  const [trackerStates, setTrackerStates] = useState<TrackerStates>({})
  const setTrackerState = (id: number, state: TrackerState) => setTrackerStates(current => ({ ...current, [id]: state }))

  function change(changes: Partial<Filters>, delay = 0) {
    wait.current = delay
    setFilters(current => ({ ...current, ...changes }))
    setShown(SHOWN_AT_FIRST)
  }
  function retry() { wait.current = 0; setAttempt(value => value + 1) }
  // The button disappears with the filters, so move focus to the results.
  function clear() { change(noFilters); document.getElementById('results-heading')?.focus() }

  // The address always shows the current filters, without adding history entries.
  useEffect(() => {
    const search = writeFilters(filters)
    if (search !== window.location.search) window.history.replaceState(window.history.state, '', window.location.pathname + search + window.location.hash)
  }, [filters])
  useEffect(() => {
    const restore = () => setFilters(readFilters(window.location.search))
    window.addEventListener('popstate', restore)
    return () => window.removeEventListener('popstate', restore)
  }, [])

  // The results stay mounted behind the detail view, keeping filters and position.
  const detailId = useDetailId()
  const resultsScroll = useRef(0)
  const openedFromResults = useRef(false)
  function rememberResults() { resultsScroll.current = window.scrollY; openedFromResults.current = true }
  function leaveDetail(event: MouseEvent<HTMLAnchorElement>) {
    // Going back keeps the history clean; a shared link has no results to go back to.
    if (openedFromResults.current) { event.preventDefault(); window.history.back() }
  }
  // Used by the top "Find scholarships" button.
  useImperativeHandle(ref, () => ({ showResults() {
    if (detailId === null) return
    if (openedFromResults.current) window.history.back()
    else window.location.hash = resultsHash
  } }))
  useLayoutEffect(() => {
    if (detailId === null) openedFromResults.current = false
    window.scrollTo(0, detailId === null ? resultsScroll.current : 0)
  }, [detailId])

  useEffect(() => {
    const controller = new AbortController()
    getJson<{ fields: string[] }>('/api/filter-options', controller.signal).then(data => {
      if (!Array.isArray(data.fields) || data.fields.some(value => typeof value !== 'string')) throw new Error('Unexpected field options')
      if (!controller.signal.aborted) { setFields(data.fields); setFieldsStatus('ready') }
    }).catch(() => { if (!controller.signal.aborted) setFieldsStatus('error') })
    return () => controller.abort()
  }, [attempt])

  useEffect(() => {
    const controller = new AbortController()
    getJson<Scheme[]>('/api/schemes', controller.signal).then(data => {
      if (!controller.signal.aborted) { setSchemes(data); setSchemesFailed(false) }
    }).catch(() => { if (!controller.signal.aborted) setSchemesFailed(true) })
    return () => controller.abort()
  }, [attempt])

  useEffect(() => {
    const controller = new AbortController()
    const timer = window.setTimeout(() => {
      loadScholarships(query, controller.signal).then(items => {
        if (!controller.signal.aborted) setResults({ query, attempt, status: 'ready', items })
      }).catch((error: unknown) => {
        if (!controller.signal.aborted) setResults({ query, attempt, status: 'error', message: error instanceof Error ? error.message : 'Could not load scholarships.' })
      })
    }, wait.current)
    return () => { window.clearTimeout(timer); controller.abort() }
  }, [query, attempt])

  // While a new search runs, the last results stay on screen, dimmed.
  const today = bangkokToday()
  const items = results?.status === 'ready'
    ? bestFirst(filters.openNow ? results.items.filter(item => statusOf(item, today).group === 'open') : results.items, today)
    : null
  const error = !loading && results.status === 'error' ? results.message : null
  const filtered = writeFilters(filters) !== ''

  return <main className="catalogue">
    {detailId !== null && <ScholarshipDetail key={detailId} id={detailId} onBack={leaveDetail} trackerStates={trackerStates} onTrackerState={setTrackerState} onShowTracker={onShowTracker} />}
    <div hidden={detailId !== null}>
      <section className="intro"><h1>Find a scholarship.</h1><p>Helping Thai students find master's and PhD scholarships in AI, data, cybersecurity and robotics.</p></section>
      <section className="results-panel" aria-labelledby="results-heading" aria-busy={loading}>
        <h2 id="results-heading" className="sr-only" tabIndex={-1}>Scholarships</h2>
        <FilterBar filters={filters} onChange={change} fields={fields} fieldsStatus={fieldsStatus} schemes={schemes} schemesFailed={schemesFailed} onRetry={retry} />
        <div className="result-line">
          <span className="result-count" role="status">{loading ? 'Searching…' : items ? `${items.length} ${items.length === 1 ? 'scholarship' : 'scholarships'}` : 'Unavailable'}</span>
          {filtered && <button type="button" className="text-button" onClick={clear}>Clear filters</button>}
        </div>
        <p className="coverage-note">Details are checked against official pages; always confirm before applying.</p>
        {filters.field && filters.possibleFields && <p className="filter-note">“Field not confirmed” means no fields are recorded: check your subject.</p>}
        {filters.thai && filters.unstated && <p className="filter-note">“Thai eligibility not confirmed” does not mean you can apply.</p>}
        {filters.closing60 && <p className="filter-note">Only confirmed deadlines in the next 60 days are listed.</p>}
        {loading && !items && <div className="state-card" role="status">Loading opportunities…<WakingNotice /></div>}
        {error && <div className="state-card" role="alert"><h3>We couldn’t load the catalogue</h3><p>{error}</p><button type="button" className="primary-button" onClick={retry}>Try again</button></div>}
        {!loading && items?.length === 0 && <div className="state-card">
          <h3>No matching scholarships yet</h3>
          <p>Try fewer filters. This catalogue is still growing, so other scholarships may exist.</p>
          {filters.thai && !filters.unstated && <p>Thai eligibility is not recorded for every scholarship. “More filters” can include those.</p>}
          {filters.q.trim() && <p>Try more specific words; very common words such as 'the' are ignored.</p>}
          <button type="button" className="primary-button" onClick={clear}>Clear filters</button>
        </div>}
        {items && items.length > 0 && <div className={loading ? 'result-grid is-updating' : 'result-grid'}>
          {items.slice(0, shown).map(item => <ScholarshipCard key={item.id} item={item} onOpen={rememberResults}
            action={isPublic
              ? <SaveStar item={item} />
              : <TrackerStar item={item} state={trackerStates[item.id]} onState={setTrackerState} onShowTracker={onShowTracker} />} />)}
        </div>}
        {items && items.length > shown && <button type="button" className="show-more" onClick={() => setShown(value => value + SHOWN_AT_FIRST)}>Show more ({items.length - shown} left)</button>}
      </section>
    </div>
    <footer className="site-footer">Scholarship Tracker · The catalogue is still growing and does not list every scholarship.</footer>
  </main>
}

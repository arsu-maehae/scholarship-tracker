import { useEffect, useImperativeHandle, useLayoutEffect, useRef, useState } from 'react'
import type { FormEvent, MouseEvent, Ref } from 'react'
import AddToTracker from './AddToTracker'
import AssistantCheckNotice from './AssistantCheckNotice'
import CalendarLinks from './CalendarLinks'
import type { TrackerState, TrackerStates } from './AddToTracker'
import CardBadges from './CardBadges'
import { countryCodes } from './countries'
import { countryName, formatDate, label, officialLink } from './catalogueData'
import type { Scholarship } from './catalogueData'
import { apiFetch, isPublic, serverHint } from './config'
import { detailHash, resultsHash, useDetailId } from './detailRoute'
import SaveToList from './SaveToList'
import ScholarshipDetail from './ScholarshipDetail'
import SourceChangeNotice from './SourceChangeNotice'
import ThaiLabel from './ThaiLabel'
import WakingNotice from './WakingNotice'
import './catalogue.css'
import './filters.css'
import './mylist.css'

type Scheme = { id: number; name: string; slug: string }
type Page = { total: number; limit: number; offset: number; items: Scholarship[] }
type Filters = { q: string; country: string; degree: string; field: string; funding: string; scheme: string; intake_year: string; closing_within_days: string; sort: string }
type Results = { status: 'loading' } | { status: 'error'; message: string } | { status: 'ready'; page: Page }
const emptyFilters: Filters = { q: '', country: '', degree: '', field: '', funding: '', scheme: '', intake_year: '', closing_within_days: '', sort: '' }
const countries = countryCodes.map(code => ({ code, name: countryName(code) }))
  .sort((a, b) => a.name.localeCompare(b.name, 'en'))
async function getJson<T>(url: string, signal: AbortSignal): Promise<T> {
  const response = await apiFetch(url, signal)
  if (!response.ok) throw new Error(`Request failed (${response.status}). ${serverHint}`)
  return response.json() as Promise<T>
}

export type CatalogueHandle = { showResults: () => void }
type Props = { ref: Ref<CatalogueHandle>; onShowTracker: (applicationId?: number) => void }

export default function Catalogue({ ref, onShowTracker }: Props) {
  const [draft, setDraft] = useState<Filters>(emptyFilters)
  const [query, setQuery] = useState('limit=20&offset=0')
  const [retry, setRetry] = useState(0)
  const [schemes, setSchemes] = useState<Scheme[]>([])
  const [schemeError, setSchemeError] = useState(false)
  const [fields, setFields] = useState<string[]>([])
  const [fieldOptionsStatus, setFieldOptionsStatus] = useState<'loading' | 'ready' | 'error'>('loading')
  const [includeUnknownFields, setIncludeUnknownFields] = useState(true)
  const [hidePast, setHidePast] = useState(false)
  const [openToThai, setOpenToThai] = useState(false)
  const [includeUnstatedEligibility, setIncludeUnstatedEligibility] = useState(true)
  const [results, setResults] = useState<Results>({ status: 'loading' })
  const [resultQuery, setResultQuery] = useState('')
  const loading = results.status === 'loading' || resultQuery !== query
  const [trackerStates, setTrackerStates] = useState<TrackerStates>({})
  const setTrackerState = (id: number, state: TrackerState) => setTrackerStates(current => ({ ...current, [id]: state }))

  // The results stay mounted behind the detail view, keeping filters and page.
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
      if (!controller.signal.aborted) { setFields(data.fields); setFieldOptionsStatus('ready') }
    }).catch(() => { if (!controller.signal.aborted) setFieldOptionsStatus('error') })
    return () => controller.abort()
  }, [retry])

  useEffect(() => {
    const controller = new AbortController()
    getJson<Scheme[]>('/api/schemes', controller.signal).then(data => {
      if (!controller.signal.aborted) { setSchemes(data); setSchemeError(false) }
    }).catch(() => { if (!controller.signal.aborted) setSchemeError(true) })
    return () => controller.abort()
  }, [retry])

  useEffect(() => {
    const controller = new AbortController()
    getJson<Page>(`/api/scholarships?${query}`, controller.signal).then(page => {
      if (!Array.isArray(page.items) || typeof page.total !== 'number') throw new Error('Unexpected API response.')
      if (!controller.signal.aborted) { setResults({ status: 'ready', page }); setResultQuery(query) }
    }).catch((error: unknown) => {
      if (!controller.signal.aborted) {
        setResults({ status: 'error', message: error instanceof Error ? error.message : 'Could not load scholarships.' })
        setResultQuery(query)
      }
    })
    return () => controller.abort()
  }, [query, retry])

  function update(key: keyof Filters, value: string) { setDraft(current => ({ ...current, [key]: value })) }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const params = new URLSearchParams({ limit: '20', offset: '0' })
    Object.entries(draft).forEach(([key, value]) => {
      const cleaned = value.trim()
      if (cleaned) params.set(key, key === 'country' ? cleaned.toUpperCase() : key === 'q' ? cleaned : cleaned.toLowerCase())
    })
    if (draft.field && includeUnknownFields) params.set('include_unknown_fields', 'true')
    if (hidePast) params.set('hide_past_deadlines', 'true')
    if (openToThai) params.set('open_to_thai', 'true')
    if (openToThai && includeUnstatedEligibility) params.set('include_unstated_eligibility', 'true')
    const next = params.toString()
    setQuery(next)
    setResults({ status: 'loading' })
    setRetry(value => value + 1)
  }
  function reset() {
    setDraft(emptyFilters); setIncludeUnknownFields(true); setHidePast(false); setQuery('limit=20&offset=0')
    setOpenToThai(false); setIncludeUnstatedEligibility(true)
    setResults({ status: 'loading' }); setRetry(value => value + 1)
  }
  function paginate(offset: number) {
    const params = new URLSearchParams(query)
    params.set('offset', String(offset)); setQuery(params.toString())
    document.getElementById('results-heading')?.focus()
  }
  const page = results.status === 'ready' && !loading ? results.page : null
  const applied = new URLSearchParams(query)
  // Keyword rank and deadline order both come before the exact-field order.
  const resultOrder = applied.get('sort') === 'deadline' ? 'ordered by deadline' : applied.has('q') ? 'ordered by keyword match' : null

  return <main className="catalogue">
      {detailId !== null && <ScholarshipDetail key={detailId} id={detailId} onBack={leaveDetail} trackerStates={trackerStates} onTrackerState={setTrackerState} onShowTracker={onShowTracker} />}
      <div hidden={detailId !== null}>
      <section className="intro"><p className="eyebrow">YOUR NEXT CHAPTER</p><h1>Find a scholarship.<br /><span>Open a new possibility.</span></h1><p>Helping Thai students find and track funded master's and PhD places in AI, data, cybersecurity and robotics. Each published entry links to its official page and shows when it was last checked. The catalogue is still growing and includes some other awards.</p></section>
      <div className="workspace">
        <aside className="filter-panel"><div className="panel-heading"><h2>Refine your search</h2><button type="button" className="text-button" onClick={reset}>Reset</button></div>
          <form onSubmit={submit}>
            <label htmlFor="keywords">Keywords</label>
            <input id="keywords" type="search" maxLength={200} placeholder="For example, leadership" value={draft.q} onChange={e => update('q', e.target.value)} aria-describedby="keywords-help" />
            <small id="keywords-help">Searches titles, schemes, descriptions and funding notes. Use "quotes" for a phrase and -word to leave a word out.</small>
            <label htmlFor="country">Study country</label>
            <select id="country" value={draft.country} onChange={e => update('country', e.target.value)} aria-describedby="country-help"><option value="">Any country</option>{countries.map(country => <option key={country.code} value={country.code}>{country.name}</option>)}</select>
            <small id="country-help">Study destination. A listed country may have no indexed scholarships yet.</small>
            <label htmlFor="degree">Degree level</label><select id="degree" value={draft.degree} onChange={e => update('degree', e.target.value)}><option value="">Any degree</option>{['bachelor', 'master', 'phd', 'master_phd'].map(value => <option key={value} value={value}>{label(value)}</option>)}</select>
            <label className="unknown-field-choice" htmlFor="open-to-thai"><input id="open-to-thai" type="checkbox" checked={openToThai} onChange={e => setOpenToThai(e.target.checked)} /><span>Open to Thai nationals</span></label>
            <label className="unknown-field-choice" htmlFor="include-unstated"><input id="include-unstated" type="checkbox" checked={includeUnstatedEligibility} onChange={e => setIncludeUnstatedEligibility(e.target.checked)} disabled={!openToThai} aria-describedby="eligibility-help" /><span>Include scholarships where this isn't stated yet</span></label>
            <small id="eligibility-help">About your nationality, not where you study. Scholarships not stated yet need a check on the official website.</small>
            <label htmlFor="field">Programme / field</label><select id="field" value={draft.field} onChange={e => update('field', e.target.value)} aria-describedby="field-help" disabled={fieldOptionsStatus !== 'ready'}><option value="">{fieldOptionsStatus === 'loading' ? 'Loading fields…' : 'Any field'}</option>{fields.map(value => <option key={value} value={value}>{label(value)}</option>)}</select>
            <small id="field-help">Choices come from indexed fields, not every possible subject.</small>
            {fieldOptionsStatus === 'error' && <small role="alert">Field choices could not load. {serverHint} <button className="text-button" type="button" onClick={() => setRetry(value => value + 1)}>Retry fields</button></small>}
            <label className="unknown-field-choice" htmlFor="include-unknown"><input id="include-unknown" type="checkbox" checked={includeUnknownFields} onChange={e => setIncludeUnknownFields(e.target.checked)} disabled={!draft.field} /><span>Include possible matches with unrecorded fields</span></label>
            <small>Possible matches need a subject check on the official website. Apply changes with Find scholarships.</small>
            <label htmlFor="funding">Funding coverage</label><select id="funding" value={draft.funding} onChange={e => update('funding', e.target.value)}><option value="">Any funding</option>{['full', 'tuition_only', 'partial', 'unknown'].map(value => <option key={value} value={value}>{label(value)}</option>)}</select>
            <label htmlFor="scheme">Scholarship scheme</label><select id="scheme" value={draft.scheme} onChange={e => update('scheme', e.target.value)}><option value="">All schemes</option>{schemes.map(scheme => <option key={scheme.slug} value={scheme.slug}>{scheme.name}</option>)}</select>
            {schemeError && <small role="alert">Scheme choices could not load. <button className="text-button" type="button" onClick={() => setRetry(value => value + 1)}>Retry</button></small>}
            <label htmlFor="year">Intake year</label><input id="year" type="number" min={1900} max={2200} step={1} placeholder="Any year" value={draft.intake_year} onChange={e => update('intake_year', e.target.value)} />
            <label htmlFor="closing">Closing within</label><select id="closing" value={draft.closing_within_days} onChange={e => update('closing_within_days', e.target.value)} aria-describedby="closing-help"><option value="">Any</option>{['30', '60', '90'].map(value => <option key={value} value={value}>{value} days</option>)}</select>
            <small id="closing-help">Choosing a period leaves out scholarships without a confirmed deadline.</small>
            <label className="unknown-field-choice" htmlFor="hide-past"><input id="hide-past" type="checkbox" checked={hidePast} onChange={e => setHidePast(e.target.checked)} /><span>Hide past deadlines</span></label>
            <label htmlFor="sort">Sort by</label><select id="sort" value={draft.sort} onChange={e => update('sort', e.target.value)}><option value="">Relevance</option><option value="deadline">Soonest deadline</option></select>
            <button className="primary-button search-button" type="submit">Find scholarships <span aria-hidden="true">→</span></button>
          </form>
        </aside>
        <section className="results-panel" aria-labelledby="results-heading" aria-busy={loading}>
          <div className="results-heading"><div><p className="eyebrow">EXPLORE OPPORTUNITIES</p><h2 id="results-heading" tabIndex={-1}>Scholarships</h2></div><span className="result-count" role="status">{loading ? 'Searching…' : page ? `${page.total} ${page.total === 1 ? 'result' : 'results'}` : 'Unavailable'}</span></div>
          <p className="coverage-note">Results come from the scholarships currently in our database. Coverage is growing; this is not a complete worldwide catalogue. An unverified call status does not confirm applications are open.</p>
          {applied.has('field') && <p className="field-search-note">{applied.get('include_unknown_fields') !== 'true' ? 'Showing recorded field matches only. Opportunities with unrecorded fields are excluded.' : resultOrder ? `Showing recorded field matches and possible matches whose fields are unrecorded, ${resultOrder}. Possible matches do not confirm eligibility.` : 'Showing recorded field matches first, then possible matches whose fields are unrecorded. Possible matches do not confirm eligibility.'}</p>}
          {applied.has('open_to_thai') && <p className="field-search-note">{applied.has('include_unstated_eligibility') ? 'Showing scholarships recorded as open to Thai nationals, and those where this is not recorded yet. “Not confirmed” does not mean you are eligible. Scholarships recorded as not open are left out.' : 'Showing only scholarships recorded as open to Thai nationals. Scholarships where this is not recorded yet are not listed.'}</p>}
          {applied.has('closing_within_days') && <p className="field-search-note">Showing confirmed deadlines in the next {applied.get('closing_within_days')} days. Scholarships without a confirmed deadline are not listed.</p>}
          {loading && <div className="state-card" role="status">Loading opportunities…<WakingNotice /></div>}
          {!loading && results.status === 'error' && <div className="state-card" role="alert"><h3>We couldn’t load the catalogue</h3><p>{results.message}</p><button className="primary-button" onClick={() => { setResults({ status: 'loading' }); setRetry(value => value + 1) }}>Try again</button></div>}
          {page?.items.length === 0 && <div className="state-card"><div className="empty-symbol" aria-hidden="true">⌕</div><h3>No matching scholarships yet</h3><p>Try fewer filters. A zero result means no matching entry in this database; other scholarships may exist.</p>{applied.has('open_to_thai') && !applied.has('include_unstated_eligibility') && <p>Thai eligibility may not be recorded yet. Tick “Include scholarships where this isn't stated yet” and search again.</p>}{applied.has('q') && <p>Try more specific words; very common words such as 'the' are ignored.</p>}<button className="primary-button" onClick={reset}>Clear filters</button></div>}
          {page && page.items.map(item => {
            const url = officialLink(item.official_url)
            return <article className="scholarship-card" key={item.id}>
              <div className="card-top"><p className="scheme-name">{item.scheme.name}</p><CardBadges item={item} /></div>
              <h3><a className="card-title-link" href={detailHash(item.id)} onClick={rememberResults}>{item.title}</a></h3><p className="cycle">{item.cycle ?? 'Cycle not recorded'}{item.intake_year ? ` · ${item.intake_year} intake` : ''}</p>
              <SourceChangeNotice changed={item.source_changed_since_check} />
              <AssistantCheckNotice item={item} />
              {item.field_match === 'exact' && <p className="field-match-note">Selected field is recorded. Check course and personal eligibility.</p>}
              {item.field_match === 'unverified' && <p className="field-match-note field-unverified">Possible match — fields unrecorded. Check whether your subject is supported.</p>}
              <div className="tags"><span className="funding-tag">{label(item.funding_category)}</span>{item.degree_levels?.map(degree => <span key={degree}>{label(degree)}</span>)}<ThaiLabel item={item} /></div>
              <dl className="card-facts card-dates">
                {item.application_opens && <div><dt>Applications open</dt><dd>{formatDate(item.application_opens)}</dd></div>}
                <div><dt>Deadline</dt><dd>{item.application_deadline ? formatDate(item.application_deadline) : 'Deadline not confirmed — check the official website'}</dd></div>
              </dl>
              {item.deadline_note && <p className="deadline-note">{item.deadline_note}</p>}
              <CalendarLinks item={item} />
              <dl className="card-facts"><div><dt>Study destinations</dt><dd>{item.countries?.length ? item.countries.map(countryName).join(' · ') : 'Not recorded'}</dd></div><div><dt>Fields of study</dt><dd>{item.fields_of_study?.length ? item.fields_of_study.map(label).join(' · ') : 'Not recorded'}</dd></div></dl>
              <details><summary>Funding and source details</summary><p>{item.funding_notes ?? 'Funding details have not been recorded.'}</p><p className="source-note">Last checked: {item.last_checked ?? 'Not recorded'}. Confirm current eligibility, coverage and dates on the official website.</p></details>
              <div className="card-footer"><a className="details-link" href={detailHash(item.id)} onClick={rememberResults}>View details<span className="sr-only">: {item.title}</span></a><span>Check official requirements</span>{url ? <a className="official-link" href={url} target="_blank" rel="noopener noreferrer">Official website <span aria-hidden="true">↗</span><span className="sr-only"> (opens in a new tab)</span></a> : <span>Official link not recorded</span>}</div>
              {isPublic
                ? <SaveToList item={item} onShowList={() => onShowTracker()} />
                : <AddToTracker item={item} place="card" state={trackerStates[item.id]} onState={setTrackerState} onShowTracker={onShowTracker} />}
            </article>
          })}
          {page && page.total > page.limit && <nav className="pagination" aria-label="Result pages"><button disabled={page.offset === 0} onClick={() => paginate(Math.max(0, page.offset - page.limit))}>Previous</button><span>{page.offset + 1}–{Math.min(page.offset + page.limit, page.total)} of {page.total}</span><button disabled={page.offset + page.limit >= page.total} onClick={() => paginate(page.offset + page.limit)}>Next</button></nav>}
        </section>
      </div>
      </div>
      <footer className="site-footer">Scholarship Discovery · Built to make your next step clearer.</footer>
    </main>
}

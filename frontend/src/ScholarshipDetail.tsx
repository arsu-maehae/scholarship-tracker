import { useEffect, useRef, useState } from 'react'
import type { MouseEvent } from 'react'
import AddToTracker from './AddToTracker'
import AssistantCheckNotice from './AssistantCheckNotice'
import CalendarLinks from './CalendarLinks'
import type { TrackerState, TrackerStates } from './AddToTracker'
import CardBadges from './CardBadges'
import { callStatus, countryName, formatDate, label, officialLink } from './catalogueData'
import type { ScholarshipDetails } from './catalogueData'
import { apiFetch, isPublic, serverHint } from './config'
import { resultsHash } from './detailRoute'
import SaveToList from './SaveToList'
import SourceChangeNotice from './SourceChangeNotice'
import WakingNotice from './WakingNotice'

type State = { status: 'loading' } | { status: 'missing' } | { status: 'error'; message: string } | { status: 'ready'; item: ScholarshipDetails }
type Props = {
  id: string; onBack: (event: MouseEvent<HTMLAnchorElement>) => void
  trackerStates: TrackerStates; onTrackerState: (id: number, state: TrackerState) => void
  onShowTracker: (applicationId?: number) => void
}

const thaiAnswer = (value: boolean | null) => value === null ? 'Not recorded' : value ? 'Yes' : 'No'
const list = (values: string[] | null, name: (value: string) => string) => values?.length ? values.map(name).join(' · ') : 'Not recorded'

// The parent gives this component key={id}, so each scholarship starts fresh.
export default function ScholarshipDetail({ id, onBack, trackerStates, onTrackerState, onShowTracker }: Props) {
  const [state, setState] = useState<State>(() => /^\d+$/.test(id) ? { status: 'loading' } : { status: 'missing' })
  const [attempt, setAttempt] = useState(0)
  const heading = useRef<HTMLHeadingElement>(null)

  useEffect(() => {
    if (!/^\d+$/.test(id)) return
    const controller = new AbortController()
    apiFetch(`/api/scholarships/${id}`, controller.signal).then(async response => {
      // 422 means an id no record can have, which reads the same to a visitor.
      if (response.status === 404 || response.status === 422) return setState({ status: 'missing' })
      if (!response.ok) throw new Error(`Request failed (${response.status}). ${serverHint}`)
      const item = await response.json() as ScholarshipDetails
      if (!controller.signal.aborted) setState({ status: 'ready', item })
    }).catch((error: unknown) => {
      if (!controller.signal.aborted) setState({ status: 'error', message: error instanceof Error ? error.message : 'Could not load this scholarship.' })
    })
    return () => controller.abort()
  }, [id, attempt])

  useEffect(() => { if (state.status === 'ready') heading.current?.focus({ preventScroll: true }) }, [state.status])

  const item = state.status === 'ready' ? state.item : null
  const url = item && officialLink(item.official_url)
  return <section className="detail-panel" aria-busy={state.status === 'loading'}>
    <a className="back-link" href={resultsHash} onClick={onBack}>← Back to results</a>
    {state.status === 'loading' && <div className="state-card" role="status">Loading scholarship…<WakingNotice /></div>}
    {state.status === 'missing' && <div className="state-card" role="alert"><h3>This scholarship is not in the public catalogue</h3><p><a className="official-link" href={resultsHash} onClick={onBack}>Back to the search results</a></p></div>}
    {state.status === 'error' && <div className="state-card" role="alert"><h3>We couldn’t load this scholarship</h3><p>{state.message}</p><button type="button" className="primary-button" onClick={() => { setState({ status: 'loading' }); setAttempt(value => value + 1) }}>Try again</button></div>}
    {item && <article className="scholarship-card scholarship-detail">
      <div className="card-top"><p className="scheme-name">{item.scheme.name}</p><CardBadges item={item} /></div>
      <h1 ref={heading} tabIndex={-1}>{item.title}</h1>
      <p className="cycle">{item.cycle ?? 'Cycle not recorded'}{item.intake_year ? ` · ${item.intake_year} intake` : ''}</p>
      <SourceChangeNotice changed={item.source_changed_since_check} />
      <AssistantCheckNotice item={item} />

      <h2>About this scholarship</h2>
      <p className="detail-text">{item.description ?? 'No description has been recorded.'}</p>

      <h2>Funding</h2>
      <div className="tags"><span className="funding-tag">{label(item.funding_category)}</span></div>
      <p className="detail-text">{item.funding_notes ?? 'Funding details have not been recorded.'}</p>

      <h2>Dates</h2>
      <dl className="card-facts card-dates">
        <div><dt>Applications open</dt><dd>{item.application_opens ? formatDate(item.application_opens) : 'Not recorded'}</dd></div>
        <div><dt>Deadline</dt><dd>{item.application_deadline ? formatDate(item.application_deadline) : 'Deadline not confirmed — check the official website'}</dd></div>
      </dl>
      {item.deadline_note && <p className="deadline-note">{item.deadline_note}</p>}
      <CalendarLinks item={item} />

      <h2>Eligibility</h2>
      <dl className="card-facts eligibility-facts">
        <div><dt>Open to Thai nationals</dt><dd>{thaiAnswer(item.open_to_thai)}</dd></div>
        <div><dt>English requirement</dt><dd>{item.english_requirement ?? 'Not recorded'}</dd></div>
        <div className="wide-fact"><dt>Who can apply</dt><dd>{item.eligibility_note ?? 'Not recorded'}</dd></div>
      </dl>

      <h2>Study details</h2>
      <dl className="card-facts">
        <div><dt>Study destinations</dt><dd>{list(item.countries, countryName)}</dd></div>
        <div><dt>Degree levels</dt><dd>{list(item.degree_levels, label)}</dd></div>
        <div><dt>Fields of study</dt><dd>{list(item.fields_of_study, label)}</dd></div>
        <div><dt>Call status</dt><dd>{callStatus(item.call_status).text}</dd></div>
      </dl>

      <h2>Official source</h2>
      <p>{url ? <a className="official-link" href={url} target="_blank" rel="noopener noreferrer">Official website <span aria-hidden="true">↗</span><span className="sr-only"> (opens in a new tab)</span></a> : 'Official link not recorded'}</p>
      <p className="source-note">Last checked: {item.last_checked ?? 'Not recorded'}. Confirm current eligibility, coverage and dates on the official website.</p>
      {isPublic
        ? <SaveToList item={item} onShowList={() => onShowTracker()} />
        : <AddToTracker item={item} place="detail" state={trackerStates[item.id]} onState={onTrackerState} onShowTracker={onShowTracker} />}
    </article>}
  </section>
}

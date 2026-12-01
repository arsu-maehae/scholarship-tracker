import { formatDate } from './catalogueData'
import type { Scholarship } from './catalogueData'
import { addToTracker } from './trackerMapping'
import type { AddResult } from './trackerMapping'

type Place = 'card' | 'detail'
// The catalogue holds these, so a scholarship's card and detail view agree.
export type TrackerState = { kind: 'saving' } | { kind: 'error'; message: string } | (AddResult & { place: Place })
export type TrackerStates = Record<number, TrackerState>
type Shared = { item: Scholarship; state: TrackerState | undefined; onState: (id: number, state: TrackerState) => void; onShowTracker: (applicationId?: number) => void }

async function add(item: Scholarship, place: Place, onState: Shared['onState']) {
  onState(item.id, { kind: 'saving' })
  try { onState(item.id, { ...await addToTracker(item), place }) }
  catch (error) { onState(item.id, { kind: 'error', message: error instanceof Error ? error.message : 'Request failed' }) }
}

function read(state: TrackerState | undefined) {
  const saved = state?.kind === 'added' || state?.kind === 'duplicate' ? state : null
  const missed = saved?.kind === 'added' && saved.unsavedDeadline
    ? ` The deadline (${formatDate(saved.unsavedDeadline)}) was not saved; add it under Tasks & deadlines.` : ''
  return { saved, missed, saving: state?.kind === 'saving', error: state?.kind === 'error' ? `Could not add this scholarship: ${state.message}` : '' }
}

/** The star on a result card. It adds; once added it opens the application and never deletes it. */
export function TrackerStar({ item, state, onState, onShowTracker }: Shared) {
  const { saved, missed, saving, error } = read(state)
  const name = saved ? 'Open in my applications' : 'Add to my tracker'
  function press() {
    if (saved) onShowTracker(saved.id)
    else if (!saving) void add(item, 'card', onState)
  }
  return <>
    {/* aria-disabled rather than disabled, so keyboard focus stays on the button. */}
    <button type="button" className={saved ? 'star star-saved' : 'star'} aria-disabled={saving} title={name} onClick={press}>
      <span aria-hidden="true">{saved ? '★' : saving ? '…' : '☆'}</span><span className="sr-only">{name}: {item.title}</span>
    </button>
    <p className="card-message" role="status">{error || (saved ? `In your tracker.${missed}` : '')}</p>
  </>
}

export default function AddToTracker({ item, state, onState, onShowTracker }: Shared) {
  const { saved, missed, saving, error } = read(state)
  const addedHere = saved?.kind === 'added' && saved.place === 'detail'
  return <div className="tracker-action" aria-live="polite">
    {!saved && <button type="button" className="primary-button" disabled={saving} onClick={() => void add(item, 'detail', onState)}>{saving ? 'Adding…' : 'Add to my tracker'}</button>}
    {error && <p role="alert">{error}</p>}
    {saved && addedHere && <p>Added to your tracker.{missed} <button type="button" className="text-button" onClick={() => onShowTracker()}>Go to My applications</button></p>}
    {saved && !addedHere && <p>Already in your tracker.{missed} <button type="button" className="text-button" onClick={() => onShowTracker(saved.id)}>Open it</button></p>}
  </div>
}

import { formatDate } from './catalogueData'
import type { Scholarship } from './catalogueData'
import { addToTracker } from './trackerMapping'
import type { AddResult } from './trackerMapping'

type Place = 'card' | 'detail'
// The catalogue holds these, so a scholarship's card and detail view agree.
export type TrackerState = { kind: 'saving' } | { kind: 'error'; message: string } | (AddResult & { place: Place })
export type TrackerStates = Record<number, TrackerState>
type Props = { item: Scholarship; place: Place; state: TrackerState | undefined; onState: (id: number, state: TrackerState) => void; onShowTracker: (applicationId?: number) => void }

export default function AddToTracker({ item, place, state, onState, onShowTracker }: Props) {
  async function add() {
    onState(item.id, { kind: 'saving' })
    try { onState(item.id, { ...await addToTracker(item), place }) }
    catch (error) { onState(item.id, { kind: 'error', message: error instanceof Error ? error.message : 'Request failed' }) }
  }
  const saved = state?.kind === 'added' || state?.kind === 'duplicate' ? state : null
  const addedHere = saved?.kind === 'added' && saved.place === place
  const missed = saved?.kind === 'added' && saved.unsavedDeadline
    ? ` The deadline (${formatDate(saved.unsavedDeadline)}) was not saved; add it under Tasks & deadlines.` : ''
  return <div className="tracker-action" aria-live="polite">
    {!saved && <button type="button" className="primary-button" disabled={state?.kind === 'saving'} onClick={() => void add()}>{state?.kind === 'saving' ? 'Adding…' : 'Add to my tracker'}</button>}
    {state?.kind === 'error' && <p role="alert">Could not add this scholarship: {state.message}</p>}
    {saved && addedHere && <p>Added to your tracker.{missed} <button type="button" className="text-button" onClick={() => onShowTracker()}>Go to My applications</button></p>}
    {saved && !addedHere && <p>Already in your tracker.{missed} <button type="button" className="text-button" onClick={() => onShowTracker(saved.id)}>Open it</button></p>}
  </div>
}

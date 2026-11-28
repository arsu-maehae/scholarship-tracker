import { useState } from 'react'
import { formatDate } from './catalogueData'
import type { Scholarship } from './catalogueData'
import { addToTracker } from './trackerMapping'
import type { AddResult } from './trackerMapping'

type State = { kind: 'idle' } | { kind: 'saving' } | { kind: 'error'; message: string } | AddResult
type Props = { item: Scholarship; onShowTracker: (applicationId?: number) => void }

export default function AddToTracker({ item, onShowTracker }: Props) {
  const [state, setState] = useState<State>({ kind: 'idle' })
  async function add() {
    setState({ kind: 'saving' })
    try { setState(await addToTracker(item)) }
    catch (error) { setState({ kind: 'error', message: error instanceof Error ? error.message : 'Request failed' }) }
  }
  return <div className="tracker-action" aria-live="polite">
    {state.kind !== 'added' && state.kind !== 'duplicate' && <button type="button" className="primary-button" disabled={state.kind === 'saving'} onClick={() => void add()}>{state.kind === 'saving' ? 'Adding…' : 'Add to my tracker'}</button>}
    {state.kind === 'error' && <p role="alert">Could not add this scholarship: {state.message}</p>}
    {state.kind === 'added' && <p>Added to your tracker.{state.unsavedDeadline && ` The deadline (${formatDate(state.unsavedDeadline)}) was not saved; add it under Tasks & deadlines.`} <button type="button" className="text-button" onClick={() => onShowTracker()}>Go to My applications</button></p>}
    {state.kind === 'duplicate' && <p>Already in your tracker. <button type="button" className="text-button" onClick={() => onShowTracker(state.id)}>Open it</button></p>}
  </div>
}

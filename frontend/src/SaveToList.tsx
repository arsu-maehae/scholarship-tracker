// The public site's replacement for "Add to my tracker": the browser's own list.
import { useState } from 'react'
import type { Scholarship } from './catalogueData'
import { MAX_ITEMS, removeEntry, saveEntry, useMyList } from './savedList'

type Props = { item: Scholarship; onShowList: () => void }

/** The star on a result card: saves, or removes from the list. */
export function SaveStar({ item }: { item: Scholarship }) {
  const { items, problem } = useMyList()
  const [refused, setRefused] = useState(false)
  const key = item.source_key
  if (!key) return null
  const entry = items.find(other => other.source_key === key)
  const full = !entry && items.length >= MAX_ITEMS
  function toggle() {
    if (!key) return
    if (entry) {
      // A status or note would be lost, so ask first.
      const edited = entry.note.trim() || entry.status !== 'interested'
      if (!edited || window.confirm(`Remove "${item.title}" with its status and note from your list?`)) removeEntry(key)
    } else if (full) setRefused(true)
    else saveEntry(key, item.title)
  }
  const message = refused && full ? `Your list is full (${MAX_ITEMS} scholarships). Remove one to add another.`
    : entry && problem === 'blocked' ? 'In your list for now only: your browser is blocking storage.' : ''
  return <>
    <button type="button" className="star" aria-pressed={!!entry} title={entry ? 'Remove from my list' : 'Save to my list'} onClick={toggle}>
      <span aria-hidden="true">{entry ? '★' : '☆'}</span><span className="sr-only">Save to my list: {item.title}</span>
    </button>
    <p className="card-message" role="status">{message}</p>
  </>
}

export default function SaveToList({ item, onShowList }: Props) {
  const { items, problem } = useMyList()
  const key = item.source_key
  if (!key) return null
  const saved = items.some(entry => entry.source_key === key)
  return <div className="tracker-action" aria-live="polite">
    {saved && <p>{problem === 'blocked' ? 'In your list for now. Your browser is blocking storage, so it will be lost when you close the page.' : 'Saved in your list, only in this browser.'} <button type="button" className="text-button" onClick={onShowList}>Open my list</button></p>}
    {!saved && items.length >= MAX_ITEMS && <p>Your list is full ({MAX_ITEMS} scholarships). Remove one to add another.</p>}
    {!saved && items.length < MAX_ITEMS && <button type="button" className="primary-button" onClick={() => saveEntry(key, item.title)}>Save to my list<span className="sr-only">: {item.title}</span></button>}
  </div>
}

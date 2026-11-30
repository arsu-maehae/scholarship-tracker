// The public site's replacement for "Add to my tracker": the browser's own list.
import type { Scholarship } from './catalogueData'
import { MAX_ITEMS, saveEntry, useMyList } from './savedList'

type Props = { item: Scholarship; onShowList: () => void }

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

// The compact card used by the results and My list. The title is the only link;
// CSS stretches it over the card, so the whole card is clickable.
import type { ReactNode } from 'react'
import { schemeLine } from './catalogueData'
import type { Scholarship } from './catalogueData'
import { CardChips } from './Chips'
import { detailHash } from './detailRoute'

// Without an item (My list, while loading or after a record is withdrawn) the card
// shows the saved title. It stays the same element, so a note being typed keeps focus.
type Props = { item: Scholarship | undefined; fallbackTitle?: string; onOpen: () => void; action?: ReactNode; children?: ReactNode }

export default function ScholarshipCard({ item, fallbackTitle, onOpen, action, children }: Props) {
  const scheme = item && schemeLine(item)
  return <article className="result-card">
    <div className="result-title">
      <h3>{item ? <a className="result-link" href={detailHash(item.id)} onClick={onOpen}>{item.title}</a> : fallbackTitle}</h3>
      {scheme && <p className="result-scheme">{scheme}</p>}
    </div>
    {action}
    {item && <CardChips item={item} />}
    {children}
  </article>
}

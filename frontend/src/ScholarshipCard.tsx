// The compact card used by the results and My list. The title is the only link;
// CSS stretches it over the card, so the whole card is clickable.
import type { ReactNode } from 'react'
import { schemeLine } from './catalogueData'
import type { Scholarship } from './catalogueData'
import { CardChips } from './Chips'
import { detailHash } from './detailRoute'
import './cards.css'

type Props = { item: Scholarship; onOpen: () => void; action?: ReactNode; children?: ReactNode }

export default function ScholarshipCard({ item, onOpen, action, children }: Props) {
  const scheme = schemeLine(item)
  return <article className="result-card">
    <div className="result-title">
      <h3><a className="result-link" href={detailHash(item.id)} onClick={onOpen}>{item.title}</a></h3>
      {scheme && <p className="result-scheme">{scheme}</p>}
    </div>
    {action}
    <CardChips item={item} />
    {children}
  </article>
}

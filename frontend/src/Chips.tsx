// The short facts shown as chips on cards and at the top of the detail page.
import { bangkokToday, label, statusOf } from './catalogueData'
import type { Scholarship } from './catalogueData'
import './cards.css'

export function StatusChips({ item }: { item: Scholarship }) {
  const status = statusOf(item, bangkokToday())
  return <>
    <li className={`chip chip-${status.group}`}>{status.text}</li>
    {status.countdown && <li className="chip chip-soon">{status.countdown}</li>}
  </>
}

const fundingShown = ['full', 'partial', 'tuition_only']

// Unknown values get no chip. The exception is a record that a filter brought in
// only as a possibility: that has to stay visibly unconfirmed.
export function CardChips({ item }: { item: Scholarship }) {
  return <ul className="chips">
    <StatusChips item={item} />
    {fundingShown.includes(item.funding_category) && <li className="chip chip-funding">{label(item.funding_category)}</li>}
    {item.open_to_thai === true && <li className="chip chip-yes"><span aria-hidden="true">✓ </span>Open to Thai applicants</li>}
    {item.open_to_thai === false && <li className="chip chip-no">Not open to Thai applicants</li>}
    {item.open_to_thai === null && item.eligibility_match === 'unverified' && <li className="chip chip-unconfirmed">Thai eligibility not confirmed</li>}
    {item.field_match === 'unverified' && <li className="chip chip-unconfirmed">Field not confirmed</li>}
    {!!item.degree_levels?.length && <li className="chip">{item.degree_levels.map(label).join(' · ')}</li>}
    {item.source_changed_since_check && <li className="chip chip-changed">Official page changed<span className="sr-only"> after our last check</span></li>}
  </ul>
}

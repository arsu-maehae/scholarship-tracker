import { bangkokToday, callStatus, closingBadge } from './catalogueData'
import type { Scholarship } from './catalogueData'

// Deadline and call-status badges, shared by the result cards and the detail view.
export default function CardBadges({ item }: { item: Scholarship }) {
  const closing = closingBadge(item.application_deadline, bangkokToday())
  const call = callStatus(item.call_status)
  return <div className="card-badges">
    {closing && <span className={`deadline-badge ${closing.past ? 'deadline-past' : 'deadline-soon'}`}>{closing.text}</span>}
    <span className={`status-badge status-${call.tone}`}>{call.text}</span>
  </div>
}

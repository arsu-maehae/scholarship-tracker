import { bangkokToday, statusOf } from './catalogueData'
import type { Scholarship } from './catalogueData'

// Status badges, shared by the result cards and the detail view.
export default function CardBadges({ item }: { item: Scholarship }) {
  const status = statusOf(item, bangkokToday())
  return <div className="card-badges">
    {status.countdown && <span className="deadline-badge deadline-soon">{status.countdown}</span>}
    <span className={`status-badge status-${status.group}`}>{status.text}</span>
  </div>
}

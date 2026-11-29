import { bangkokToday, calendarLinks } from './catalogueData'
import type { Scholarship } from './catalogueData'

// Shared by the result cards and the detail view. Nothing is shown without a
// confirmed deadline that is today or later.
export default function CalendarLinks({ item }: { item: Scholarship }) {
  const links = calendarLinks(item, bangkokToday())
  if (!links) return null
  return <p className="calendar-links">
    <a className="official-link" href={links.file}>Add to calendar<span className="sr-only">: {item.title}</span></a>
    <a className="official-link" href={links.google} target="_blank" rel="noopener noreferrer">Google Calendar <span aria-hidden="true">↗</span><span className="sr-only">: {item.title} (opens in a new tab)</span></a>
  </p>
}

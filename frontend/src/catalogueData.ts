// Catalogue types, display labels and date rules, kept out of the components.
import { apiUrl } from './config'

export type Scholarship = {
  id: number; source_key: string | null; title: string; scheme: { name: string; slug: string }
  cycle: string | null; intake_year: number | null
  countries: string[] | null; degree_levels: string[] | null
  fields_of_study: string[] | null; funding_category: string
  // null: not stated or not yet checked, which is not the same as false.
  open_to_thai: boolean | null; eligibility_note: string | null; english_requirement: string | null
  eligibility_match?: 'not_filtered' | 'confirmed' | 'unverified'
  field_match?: 'not_filtered' | 'exact' | 'unverified'
  funding_notes: string | null; call_status: string
  official_url: string | null; last_checked: string | null
  // null means the owner did the check.
  checked_by: 'owner' | 'assistant' | null
  application_opens: string | null; application_deadline: string | null; deadline_note: string | null
  source_changed_since_check: boolean
}
// The detail endpoint adds the description, which the list leaves out.
export type ScholarshipDetails = Scholarship & { description: string | null }

export function officialLink(value: string | null) {
  if (!value) return null
  try { const url = new URL(value); return ['https:', 'http:'].includes(url.protocol) ? url.href : null } catch { return null }
}

const calls: Record<string, string> = { open: 'Call open', upcoming: 'Upcoming call', closed: 'Call closed' }
export const callStatus = (value: string) => value in calls
  ? { tone: value, text: calls[value] }
  : { tone: 'unknown', text: 'Call unverified' }

const labels: Record<string, string> = {
  bachelor: "Bachelor's", master: "Master's", phd: 'PhD', master_phd: 'Combined master’s / PhD',
  full: 'Full funding', tuition_only: 'Tuition only', partial: 'Partial funding', unknown: 'Unverified',
  ai: 'Artificial intelligence', 'data-science': 'Data science', 'software-engineering': 'Software engineering',
  robotics: 'Robotics', cybersecurity: 'Cybersecurity',
}
export const label = (value: string) => labels[value] ?? value.replaceAll('-', ' ')

const countryNames = new Intl.DisplayNames(['en'], { type: 'region' })
export const countryName = (value: string) => countryNames.of(value) ?? value

// Dates arrive as YYYY-MM-DD. Formatting in UTC keeps the day from shifting.
const dateFormat = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' })
export const formatDate = (value: string) => dateFormat.format(new Date(`${value}T00:00:00Z`))

// The same "today" as the backend filters: the date in Bangkok.
const bangkokFormat = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Bangkok', year: 'numeric', month: '2-digit', day: '2-digit' })
export const bangkokToday = (now = new Date()) => bangkokFormat.format(now)

const compactDate = (value: Date) => value.toISOString().slice(0, 10).replaceAll('-', '')

// The .ics file comes from the backend. The Google link is built from the same
// facts, as an all-day event, with no tracking parameters.
export function calendarLinks(item: Scholarship, today: string) {
  const deadline = item.application_deadline
  if (!deadline || deadline < today) return null
  const start = new Date(`${deadline}T00:00:00Z`)
  const end = new Date(start.getTime() + 86_400_000)
  const google = (note: string | null) => 'https://calendar.google.com/calendar/render?' + new URLSearchParams({
    action: 'TEMPLATE',
    text: `Deadline: ${item.title}`,
    dates: `${compactDate(start)}/${compactDate(end)}`,
    details: [note, item.official_url && `Official page: ${item.official_url}`,
      'Confirm the deadline on the official website before relying on it'].filter(Boolean).join('\n'),
  }).toString()
  const full = google(item.deadline_note)
  // A very long note would make an address that is refused; leave the note out then.
  return { file: apiUrl(`/api/scholarships/${item.id}/deadline.ics`), google: full.length > 6000 ? google(null) : full }
}

export function closingBadge(deadline: string | null, today: string) {
  if (!deadline) return null
  const days = Math.round((Date.parse(deadline) - Date.parse(today)) / 86_400_000)
  if (days < 0) return { text: 'Deadline passed', past: true }
  if (days > 30) return null
  if (days === 0) return { text: 'Closes today', past: false }
  return { text: `Closes in ${days} ${days === 1 ? 'day' : 'days'}`, past: false }
}

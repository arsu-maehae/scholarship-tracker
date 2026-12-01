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

const labels: Record<string, string> = {
  bachelor: "Bachelor's", master: "Master's", phd: 'PhD', master_phd: 'Combined master’s / PhD',
  full: 'Full funding', tuition_only: 'Tuition only', partial: 'Partial funding', unknown: 'Not recorded',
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

// What a visitor needs to know, in plain words, from the recorded dates and call
// status. The first matching rule wins. "Open" is only said when the record says
// the call is open, or today lies between a recorded opening date and deadline.
export type StatusGroup = 'open' | 'upcoming' | 'unconfirmed' | 'ended'
export type Status = { group: StatusGroup; text: string; countdown: string | null }
type Dated = Pick<Scholarship, 'application_opens' | 'application_deadline' | 'call_status'>

export function statusOf(item: Dated, today: string): Status {
  const { application_opens: opens, application_deadline: deadline, call_status: call } = item
  const status = (group: StatusGroup, text: string, countdown: string | null = null) => ({ group, text, countdown })
  const closes = deadline ? ` · closes ${formatDate(deadline)}` : ''
  if (deadline && deadline < today) return status('ended', 'Deadline passed')
  if (call === 'closed') return status('ended', 'Closed')
  if (opens && opens > today) return status('upcoming', `Opens ${formatDate(opens)}`)
  if (call === 'upcoming' && !opens) return status('upcoming', `Opens soon${closes}`)
  if (call === 'open' || (opens && deadline)) {
    return deadline ? status('open', `Open${closes}`, countdown(deadline, today)) : status('open', 'Applications open')
  }
  return status('unconfirmed', deadline ? `Closes ${formatDate(deadline)}` : 'Dates not confirmed')
}

// Shown only in the last 30 days.
function countdown(deadline: string, today: string) {
  const days = Math.round((Date.parse(deadline) - Date.parse(today)) / 86_400_000)
  if (days > 30) return null
  if (days === 0) return 'Closes today'
  return `Closes in ${days} ${days === 1 ? 'day' : 'days'}`
}

// "Programme overview - …" is our own bookkeeping, not a cycle a reader can use.
const overview = /^programme overview\s*[-–—]\s*/i

/** The cycle and intake year, without saying the same year twice. */
export function cycleLine(item: Pick<Scholarship, 'cycle' | 'intake_year'>) {
  const cycle = item.cycle && !overview.test(item.cycle) ? item.cycle : null
  const year = item.intake_year === null ? null : String(item.intake_year)
  return [cycle, year && !cycle?.includes(year) ? `${year} intake` : null].filter(Boolean).join(' · ') || null
}

/** The useful part of an overview label, such as "University calls vary". */
export function datesVary(cycle: string | null) {
  if (!cycle || !overview.test(cycle) || !/vary/i.test(cycle)) return null
  const rest = cycle.replace(overview, '')
  return rest.charAt(0).toUpperCase() + rest.slice(1)
}

/** The scheme name, or null when it only repeats the title. */
export function schemeLine(item: Pick<Scholarship, 'title' | 'scheme'>) {
  return item.scheme.name.trim().toLowerCase() === item.title.trim().toLowerCase() ? null : item.scheme.name
}

const groupOrder: Record<StatusGroup, number> = { open: 0, upcoming: 1, unconfirmed: 2, ended: 3 }
// Earlier dates first; a missing date goes after every date.
const byDate = (a: string | null, b: string | null) => a === b ? 0 : a === null ? 1 : b === null ? -1 : a < b ? -1 : 1

/** Open now (soonest deadline first), then upcoming (soonest opening first), then
 *  dates not confirmed, then closed or passed (most recent first). The API's
 *  deadline order does not know about call status, so this is done here. */
export function bestFirst<T extends Dated & { id: number }>(items: T[], today: string) {
  const group = (item: T) => statusOf(item, today).group
  return [...items].sort((a, b) => {
    const rank = groupOrder[group(a)] - groupOrder[group(b)]
    if (rank) return rank
    const [x, y] = [a.application_deadline, b.application_deadline]
    const within = group(a) === 'upcoming' ? byDate(a.application_opens, b.application_opens) || byDate(x, y)
      : group(a) === 'ended' ? (x && y ? byDate(y, x) : byDate(x, y))
        : byDate(x, y)
    return within || a.id - b.id
  })
}

/** My list: coming deadlines first (soonest first), then none recorded, then
 *  closed or passed (most recent first), then records no longer in the catalogue. */
export function byDeadline<T extends { record?: Dated }>(rows: T[], today: string) {
  const rank = ({ record }: T) => !record ? 3 : statusOf(record, today).group === 'ended' ? 2 : record.application_deadline ? 0 : 1
  return [...rows].sort((a, b) => {
    const difference = rank(a) - rank(b)
    if (difference) return difference
    const [x, y] = [a.record?.application_deadline ?? null, b.record?.application_deadline ?? null]
    if (rank(a) === 0) return byDate(x, y)
    return x && y ? byDate(y, x) : byDate(x, y)
  })
}

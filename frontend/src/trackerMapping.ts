// Turns a catalogue scholarship into a tracker application through the existing
// tracker API. Only values the catalogue actually records are copied; anything
// unknown, or without a matching tracker field, is left out.
import { api } from './api'
import { countryName, label } from './catalogueData'
import type { Scholarship } from './catalogueData'

const TRACKER_TEXT_LIMIT = 10000 // longest value the tracker's text fields accept

function fundingText(item: Scholarship) {
  const category = item.funding_category === 'unknown' ? null : label(item.funding_category)
  const full = [category, item.funding_notes].filter(Boolean).join('\n')
  // Catalogue notes may be longer than the tracker allows; never cut them short.
  return (full.length > TRACKER_TEXT_LIMIT ? category : full) || null
}

export function applicationFor(item: Scholarship) {
  return {
    title: item.title,
    provider: item.scheme.name,
    source_url: item.official_url,
    cycle: item.cycle,
    intake: item.intake_year === null ? null : String(item.intake_year),
    destination: item.countries?.length ? item.countries.map(countryName).join(' · ') : null,
    degree: item.degree_levels?.length ? item.degree_levels.map(label).join(' · ') : null,
    funding: fundingText(item),
    deadline_details: item.deadline_note,
  }
}

export function deadlineFor(item: Scholarship) {
  if (!item.application_deadline) return null
  return { label: 'Application deadline', kind: 'official', due_date: item.application_deadline, due_time: null, timezone: null }
}

export type AddResult =
  | { kind: 'added'; id: number; unsavedDeadline: string | null }
  | { kind: 'duplicate'; id: number }

export async function addToTracker(item: Scholarship): Promise<AddResult> {
  let created: { id: number }
  try {
    created = await api<{ id: number }>('/api/applications', 'POST', applicationFor(item))
  } catch (error) {
    const id = (error as { existingId?: number }).existingId
    if (id !== undefined) return { kind: 'duplicate', id }
    throw error
  }
  const deadline = deadlineFor(item)
  if (!deadline) return { kind: 'added', id: created.id, unsavedDeadline: null }
  // A second request: if it fails the application still exists, so say so.
  try {
    await api(`/api/applications/${created.id}/deadlines`, 'POST', deadline)
  } catch {
    return { kind: 'added', id: created.id, unsavedDeadline: deadline.due_date }
  }
  return { kind: 'added', id: created.id, unsavedDeadline: null }
}

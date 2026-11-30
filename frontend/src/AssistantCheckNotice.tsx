import { formatDate } from './catalogueData'
import type { Scholarship } from './catalogueData'

// Shared by the result cards and the detail view. Readers must be able to tell an
// AI assistant's check from the owner's.
export default function AssistantCheckNotice({ item }: { item: Scholarship }) {
  if (item.checked_by !== 'assistant' || !item.last_checked) return null
  return <p className="assistant-check-notice">Checked by AI assistant against the official page on {formatDate(item.last_checked)}. Confirm before applying.</p>
}

import type { Scholarship } from './catalogueData'

// The small eligibility label on a result card. An unknown value is only
// labelled when the filter brought the record in as a possibility.
export default function ThaiLabel({ item }: { item: Scholarship }) {
  if (item.open_to_thai === true) return <span className="thai-yes">Open to Thai applicants</span>
  if (item.open_to_thai === false) return <span className="thai-no">Not open to Thai applicants</span>
  if (item.eligibility_match === 'unverified') return <span className="thai-unverified">Thai eligibility not confirmed</span>
  return null
}

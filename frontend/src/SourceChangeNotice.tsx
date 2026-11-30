// Shown on cards and the detail view when the official page changed after our last check.
export default function SourceChangeNotice({ changed }: { changed: boolean }) {
  return changed ? <p className="source-changed-notice">Official page changed after our last check — confirm details on the official website</p> : null
}

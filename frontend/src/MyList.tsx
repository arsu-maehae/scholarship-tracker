import { useEffect, useState } from 'react'
import type { ChangeEvent } from 'react'
import { bangkokToday, byDeadline } from './catalogueData'
import type { Scholarship } from './catalogueData'
import { loadScholarships } from './loadScholarships'
import { MAX_FILE_BYTES, MAX_NOTE, parseList, removeEntry, replaceList, serializeList, statusNames, updateEntry, useMyList } from './savedList'
import type { Entry, Status } from './savedList'
import ScholarshipCard from './ScholarshipCard'
import WakingNotice from './WakingNotice'
import './cards.css'
import './catalogue.css'
import './mylist.css'

type Records = Map<string, Scholarship>
type Catalogue = { status: 'loading' } | { status: 'error'; message: string } | { status: 'ready'; records: Records }

// Every published record, so saved items can show today's catalogue values.
async function loadRecords(signal: AbortSignal): Promise<Records> {
  const items = await loadScholarships('', signal)
  return new Map(items.flatMap(item => item.source_key ? [[item.source_key, item] as const] : []))
}

const countOf = (count: number) => `${count} ${count === 1 ? 'scholarship' : 'scholarships'}`

function download(items: Entry[]) {
  const url = URL.createObjectURL(new Blob([serializeList(items)], { type: 'application/json' }))
  const link = document.createElement('a')
  link.href = url
  link.download = `scholarship-list-${bangkokToday()}.json`
  link.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function SavedItem({ entry, record, missing, onOpen }: { entry: Entry; record: Scholarship | undefined; missing: boolean; onOpen: () => void }) {
  const title = record?.title ?? entry.title
  function remove() {
    if (!entry.note.trim() || window.confirm(`Remove "${title}" and its note from your list?`)) removeEntry(entry.source_key)
  }
  const fields = <div className="saved-fields">
    <label>Status
      <select value={entry.status} onChange={event => updateEntry(entry.source_key, { status: event.target.value as Status })}>
        {Object.entries(statusNames).map(([value, name]) => <option key={value} value={value}>{name}</option>)}
      </select>
    </label>
    <label>Note
      <textarea rows={1} maxLength={MAX_NOTE} value={entry.note} onChange={event => updateEntry(entry.source_key, { note: event.target.value })} />
    </label>
    <button type="button" className="text-button" onClick={remove}>Remove<span className="sr-only">: {title}</span></button>
  </div>
  if (record) return <ScholarshipCard item={record} onOpen={onOpen}>{fields}</ScholarshipCard>
  return <article className="result-card">
    <div className="result-title"><h3>{title}</h3></div>
    {missing && <p className="card-message">This scholarship is no longer in the public catalogue. Check the official website before relying on it.</p>}
    {fields}
  </article>
}

export default function MyList({ active, onOpen }: { active: boolean; onOpen: () => void }) {
  const { items, problem } = useMyList()
  const [catalogue, setCatalogue] = useState<Catalogue>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)
  const [message, setMessage] = useState('')
  const wanted = active && items.length > 0
  const rows = byDeadline(items.map(entry => ({ entry, record: catalogue.status === 'ready' ? catalogue.records.get(entry.source_key) : undefined })), bangkokToday())

  // Loaded again each time the list is opened; the last values stay while it loads.
  useEffect(() => {
    if (!wanted) return
    const controller = new AbortController()
    loadRecords(controller.signal).then(records => {
      if (!controller.signal.aborted) setCatalogue({ status: 'ready', records })
    }).catch((error: unknown) => {
      if (!controller.signal.aborted) setCatalogue({ status: 'error', message: error instanceof Error ? error.message : 'Could not load the catalogue.' })
    })
    return () => controller.abort()
  }, [wanted, attempt])

  async function importFile(event: ChangeEvent<HTMLInputElement>) {
    const input = event.target
    const file = input.files?.[0]
    if (!file) return
    setMessage('')
    try {
      if (file.size > MAX_FILE_BYTES) throw new Error('This file is too large to be a list from this site.')
      const next = parseList(await file.text())
      if (window.confirm(`Replace your list (${countOf(items.length)}) with the ${countOf(next.length)} in this file?`)) {
        replaceList(next)
        setMessage(`Imported ${countOf(next.length)}.`)
      }
    } catch (error) {
      setMessage(`Nothing was imported. ${error instanceof Error ? error.message : 'The file could not be read.'}`)
    } finally {
      input.value = '' // so the same file can be chosen again
    }
  }

  return <main className="catalogue">
    <section className="detail-panel" aria-labelledby="my-list-heading">
      <h1 id="my-list-heading">My list</h1>
      <p className="coverage-note">Saved only in this browser. Clearing browser data deletes it. Export the list to keep a copy or to move it to another device.</p>
      {problem === 'blocked' && <p className="source-changed-notice" role="alert">Your browser is blocking storage, so changes are not saved. Export the list if you want to keep it.</p>}
      {problem === 'unreadable' && <p className="source-changed-notice" role="alert">The list stored in this browser could not be read, so it is not shown. Saving or importing starts a new list and keeps a copy of the old data in this browser.</p>}
      <div className="list-tools">
        <button type="button" className="primary-button" disabled={items.length === 0} onClick={() => download(items)}>Export list</button>
        <label className="import-choice">Import a list (replaces this one)<input type="file" accept=".json,application/json" onChange={event => void importFile(event)} /></label>
      </div>
      <p className="list-message" role="status">{message}</p>
      {items.length === 0 && <div className="state-card"><h3>Nothing saved yet</h3><p>Press ☆ on a scholarship to keep it here.</p></div>}
      {wanted && catalogue.status === 'loading' && <div className="state-card" role="status">Loading current deadlines…<WakingNotice /></div>}
      {items.length > 0 && catalogue.status === 'error' && <div className="state-card" role="alert"><h3>Current deadlines can’t be loaded</h3><p>{catalogue.message}</p><button type="button" className="primary-button" onClick={() => { setCatalogue({ status: 'loading' }); setAttempt(value => value + 1) }}>Try again</button></div>}
      <div className="saved-list">
        {rows.map(({ entry, record }) => <SavedItem key={entry.source_key} entry={entry} record={record} missing={catalogue.status === 'ready' && !record} onOpen={onOpen} />)}
      </div>
    </section>
  </main>
}

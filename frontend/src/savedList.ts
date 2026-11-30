// The visitor's own list on the public site. It is kept only in this browser's
// localStorage and is never sent to a server. Storage may be blocked or full; the
// list then lives in memory until the page closes.
import { useSyncExternalStore } from 'react'

export const statusNames = { interested: 'Interested', preparing: 'Preparing', submitted: 'Submitted', result: 'Result received' }
export type Status = keyof typeof statusNames
// Only stable values are kept. Deadlines always come from the live catalogue.
export type Entry = { source_key: string; title: string; status: Status; note: string }
export type ListState = { items: Entry[]; problem: null | 'blocked' | 'unreadable' }

export const MAX_ITEMS = 200
export const MAX_NOTE = 1000
export const MAX_TITLE = 250
export const MAX_FILE_BYTES = 1024 * 1024
const STORAGE_KEY = 'scholarship-tracker.my-list'
const BACKUP_KEY = `${STORAGE_KEY}.unreadable`
const FORMAT = 'scholarship-tracker-list'
const SOURCE_KEY = /^[a-z0-9][a-z0-9._:/-]{0,199}$/

const hasExactly = (value: unknown, keys: string[]): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value)
  && Object.keys(value).length === keys.length && keys.every(key => Object.hasOwn(value, key))

function refuse(why: string): never { throw new Error(why) }

/** The one check for stored and imported lists. Anything unexpected refuses the whole list. */
export function parseList(text: string): Entry[] {
  let data: unknown
  const body = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text // a byte order mark
  try { data = JSON.parse(body) } catch { refuse('This is not a JSON file.') }
  if (!hasExactly(data, ['format', 'version', 'items']) || data.format !== FORMAT) refuse('This is not a list exported from this site.')
  if (data.version !== 1) refuse('This list comes from a different version of this site.')
  const items = data.items
  if (!Array.isArray(items) || items.length > MAX_ITEMS) refuse(`A list holds at most ${MAX_ITEMS} scholarships.`)
  const seen = new Set<string>()
  return items.map((item: unknown, index) => {
    const bad = `Item ${index + 1} in this file is not valid.`
    if (!hasExactly(item, ['source_key', 'title', 'status', 'note'])) refuse(bad)
    const { source_key, title, status, note } = item
    if (typeof source_key !== 'string' || !SOURCE_KEY.test(source_key) || seen.has(source_key)) refuse(bad)
    if (typeof title !== 'string' || !title.trim() || title.length > MAX_TITLE) refuse(bad)
    if (typeof status !== 'string' || !Object.hasOwn(statusNames, status)) refuse(bad)
    if (typeof note !== 'string' || note.length > MAX_NOTE) refuse(bad)
    seen.add(source_key)
    return { source_key, title, status: status as Status, note }
  })
}

export const serializeList = (items: Entry[]) => JSON.stringify({ format: FORMAT, version: 1, items }, null, 2)

let state: ListState | null = null
const listeners = new Set<() => void>()

function load(): ListState {
  let raw: string | null
  try { raw = window.localStorage.getItem(STORAGE_KEY) } catch { return { items: state?.items ?? [], problem: 'blocked' } }
  if (raw === null) return { items: [], problem: null }
  try { return { items: parseList(raw), problem: null } } catch { return { items: [], problem: 'unreadable' } }
}
const current = () => state ??= load()

function publish(next: ListState) {
  state = next
  listeners.forEach(listener => listener())
}

function save(items: Entry[]) {
  let problem: ListState['problem'] = null
  try {
    // Keep a copy of data that could not be read before writing over it.
    if (current().problem === 'unreadable') {
      const raw = window.localStorage.getItem(STORAGE_KEY)
      if (raw !== null) window.localStorage.setItem(BACKUP_KEY, raw)
    }
    window.localStorage.setItem(STORAGE_KEY, serializeList(items))
  } catch { problem = 'blocked' }
  publish({ items, problem })
}

export function saveEntry(source_key: string, title: string) {
  const { items } = current()
  if (items.length >= MAX_ITEMS || !SOURCE_KEY.test(source_key) || items.some(item => item.source_key === source_key)) return
  save([...items, { source_key, title: title.slice(0, MAX_TITLE), status: 'interested', note: '' }])
}
export const updateEntry = (key: string, changes: { status?: Status; note?: string }) =>
  save(current().items.map(item => item.source_key === key ? { ...item, ...changes } : item))
export const removeEntry = (key: string) => save(current().items.filter(item => item.source_key !== key))
export const replaceList = (items: Entry[]) => save(items)

// Another tab of this site changed the list.
function onStorage(event: StorageEvent) {
  if (event.key === STORAGE_KEY || event.key === null) publish(load())
}
function subscribe(listener: () => void) {
  listeners.add(listener)
  window.addEventListener('storage', onStorage) // added once, however often this runs
  return () => {
    listeners.delete(listener)
    if (listeners.size === 0) window.removeEventListener('storage', onStorage)
  }
}
export const useMyList = () => useSyncExternalStore(subscribe, current)

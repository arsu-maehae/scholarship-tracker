// Build settings (docs/DEPLOY.md). Vite replaces these values when it builds.
export const isPublic = import.meta.env.VITE_APP_MODE === 'public'

// Empty locally, so requests stay relative and go through the Vite proxy.
const apiBase = (import.meta.env.VITE_API_BASE ?? '').replace(/\/+$/, '')
export const apiUrl = (path: string) => apiBase + path

export const serverHint = isPublic
  ? 'The server may be waking up after a quiet period. Wait a few seconds and try again.'
  : 'Check that the backend is running and try again.'

/** A catalogue request. A network failure gets a readable message; an abort stays an abort. */
export async function apiFetch(path: string, signal: AbortSignal) {
  try {
    return await fetch(apiUrl(path), { signal })
  } catch (error) {
    if (signal.aborted) throw error
    throw new Error(`Could not reach the server. ${serverHint}`, { cause: error })
  }
}

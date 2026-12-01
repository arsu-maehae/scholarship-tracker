import { useEffect, useState } from 'react'
import { isPublic } from './config'

const SLOW_AFTER = 4000 // milliseconds

// Rendered inside a loading message. The free hosting and database rest when nobody
// visits, so a first request can be slow.
export default function WakingNotice() {
  const [slow, setSlow] = useState(false)
  useEffect(() => {
    const timer = window.setTimeout(() => setSlow(true), SLOW_AFTER)
    return () => window.clearTimeout(timer)
  }, [])
  return isPublic && slow ? <p className="waking-notice">The server is waking up. The first visit after a quiet period can take a few seconds.</p> : null
}

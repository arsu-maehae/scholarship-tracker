import { useEffect, useRef, useState } from 'react'
import './App.css'
import Catalogue from './Catalogue'
import type { CatalogueHandle } from './Catalogue'
import { isPublic } from './config'
import MyList from './MyList'
import Tracker from './Tracker'
import type { TrackerHandle } from './Tracker'

// 'tracker' is the private PostgreSQL tracker locally, and the browser list on the public site.
type View = 'catalogue' | 'tracker'
const views: [View, string][] = [['catalogue', 'Find scholarships'], ['tracker', isPublic ? 'My list' : 'My applications']]

export default function App() {
  const [view, setView] = useState<View>('catalogue')
  const tracker = useRef<TrackerHandle>(null)
  const catalogue = useRef<CatalogueHandle>(null)
  // A changed address (a detail link, or Back) always refers to the catalogue.
  useEffect(() => {
    const showCatalogue = () => setView('catalogue')
    window.addEventListener('hashchange', showCatalogue)
    return () => window.removeEventListener('hashchange', showCatalogue)
  }, [])
  function showTracker(applicationId?: number) {
    setView('tracker')
    if (applicationId !== undefined) tracker.current?.open(applicationId)
  }
  // Pressed while already in the catalogue, "Find scholarships" leaves a detail page.
  // Coming from the tracker, it shows the catalogue as it was left.
  function choose(next: View) {
    if (next === 'catalogue' && view === 'catalogue') catalogue.current?.showResults()
    setView(next)
  }
  return <>
    <header className="top-bar">
      <span className="brand">Scholarship Tracker</span>
      <nav className="view-switch" aria-label="Main">
        {views.map(([key, name]) => <button type="button" key={key} aria-current={view === key ? 'page' : undefined} onClick={() => choose(key)}>{name}</button>)}
      </nav>
      <span className="local-label">{view === 'catalogue' ? 'Early catalogue' : isPublic ? 'Saved only in this browser' : 'Your private workspace'}</span>
    </header>
    {/* Both views stay mounted, so switching never discards an unsaved edit or a search. */}
    <div hidden={view !== 'catalogue'}><Catalogue ref={catalogue} onShowTracker={showTracker} /></div>
    <div hidden={view !== 'tracker'}>{isPublic
      ? <MyList active={view === 'tracker'} onOpen={() => setView('catalogue')} />
      : <Tracker ref={tracker} active={view === 'tracker'} />}</div>
  </>
}

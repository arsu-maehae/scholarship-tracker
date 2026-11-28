import { useState } from 'react'
import './App.css'
import Catalogue from './Catalogue'
import Tracker from './Tracker'

type View = 'catalogue' | 'tracker'
const views: [View, string][] = [['catalogue', 'Find scholarships'], ['tracker', 'My applications']]

export default function App() {
  const [view, setView] = useState<View>('catalogue')
  return <>
    <header className="top-bar">
      <span className="brand">Scholarship Tracker</span>
      <nav className="view-switch" aria-label="Main">
        {views.map(([key, name]) => <button type="button" key={key} aria-current={view === key ? 'page' : undefined} onClick={() => setView(key)}>{name}</button>)}
      </nav>
      <span className="local-label">{view === 'tracker' ? 'Your private workspace' : 'Early catalogue'}</span>
    </header>
    {/* Both views stay mounted, so switching never discards an unsaved edit or a search. */}
    <div hidden={view !== 'catalogue'}><Catalogue /></div>
    <div hidden={view !== 'tracker'}><Tracker /></div>
  </>
}

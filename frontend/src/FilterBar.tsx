// The filters above the results. Every control applies at once.
import { useState } from 'react'
import { countryName, label } from './catalogueData'
import { serverHint } from './config'
import { countryCodes } from './countries'
import { degreeValues, fundingValues, moreCount } from './filters'
import type { Filters } from './filters'
import './filters.css'

export type Scheme = { id: number; name: string; slug: string }
type Props = {
  filters: Filters; onChange: (changes: Partial<Filters>, wait?: number) => void
  fields: string[]; fieldsStatus: 'loading' | 'ready' | 'error'
  schemes: Scheme[]; schemesFailed: boolean; onRetry: () => void
}

const countries = countryCodes.map(code => ({ code, name: countryName(code) }))
  .sort((a, b) => a.name.localeCompare(b.name, 'en'))

export default function FilterBar({ filters, onChange, fields, fieldsStatus, schemes, schemesFailed, onRetry }: Props) {
  const [more, setMore] = useState(false)
  const used = moreCount(filters)
  const quick: [string, boolean, Partial<Filters>][] = [
    ['Open now', filters.openNow, { openNow: !filters.openNow }],
    ['Closing in 60 days', filters.closing60, { closing60: !filters.closing60 }],
    ['Full funding', filters.funding === 'full', { funding: filters.funding === 'full' ? '' : 'full' }],
    ['Open to Thai', filters.thai, { thai: !filters.thai }],
    // One degree at a time: the API filters on a single value.
    ['Master’s', filters.degree === 'master', { degree: filters.degree === 'master' ? '' : 'master' }],
    ['PhD', filters.degree === 'phd', { degree: filters.degree === 'phd' ? '' : 'phd' }],
  ]
  // A shared address can name a field before, or without, the list of choices.
  const fieldChoices = filters.field && !fields.includes(filters.field) ? [filters.field, ...fields] : fields

  return <div className="filter-bar">
    <div role="search" className="search-row">
      <input type="search" aria-label="Search scholarships" placeholder="Search, for example robotics" maxLength={200}
        value={filters.q} onChange={event => onChange({ q: event.target.value }, 300)} />
    </div>
    <div className="quick-filters" role="group" aria-label="Quick filters">
      {quick.map(([name, pressed, changes]) => <button type="button" key={name} className="toggle-chip" aria-pressed={pressed} onClick={() => onChange(changes)}>{name}</button>)}
    </div>
    <div className="filter-row">
      <select aria-label="Field of study" value={filters.field} onChange={event => onChange({ field: event.target.value })}>
        <option value="">{fieldsStatus === 'loading' ? 'Loading fields…' : 'Any field'}</option>
        {fieldChoices.map(value => <option key={value} value={value}>{label(value)}</option>)}
      </select>
      <button type="button" className="more-toggle" aria-expanded={more} aria-controls="more-filters" onClick={() => setMore(!more)}>
        More filters{used > 0 && ` (${used})`}<span aria-hidden="true"> {more ? '▴' : '▾'}</span>
      </button>
    </div>
    {fieldsStatus === 'error' && <p className="filter-error" role="alert">Field choices could not load. {serverHint} <button className="text-button" type="button" onClick={onRetry}>Retry</button></p>}
    <div id="more-filters" className="more-filters" hidden={!more}>
      <label>Study country
        <select value={filters.country} onChange={event => onChange({ country: event.target.value })}>
          <option value="">Any country</option>
          {countries.map(country => <option key={country.code} value={country.code}>{country.name}</option>)}
        </select>
      </label>
      <label>Degree level
        <select value={filters.degree} onChange={event => onChange({ degree: event.target.value })}>
          <option value="">Any degree</option>
          {degreeValues.map(value => <option key={value} value={value}>{label(value)}</option>)}
        </select>
      </label>
      <label>Funding
        <select value={filters.funding} onChange={event => onChange({ funding: event.target.value })}>
          <option value="">Any funding</option>
          {fundingValues.map(value => <option key={value} value={value}>{label(value)}</option>)}
        </select>
      </label>
      <label>Scholarship scheme
        <select value={filters.scheme} onChange={event => onChange({ scheme: event.target.value })}>
          <option value="">All schemes</option>
          {schemes.map(scheme => <option key={scheme.slug} value={scheme.slug}>{scheme.name}</option>)}
        </select>
      </label>
      <label>Intake year
        <input type="number" inputMode="numeric" min={1900} max={2200} step={1} placeholder="Any year" value={filters.year} onChange={event => onChange({ year: event.target.value }, 300)} />
      </label>
      <div className="filter-checks">
        <label><input type="checkbox" checked={filters.unstated} disabled={!filters.thai} onChange={event => onChange({ unstated: event.target.checked })} />
          <span>With “Open to Thai”: also show where this isn't stated</span></label>
        <label><input type="checkbox" checked={filters.possibleFields} disabled={!filters.field} onChange={event => onChange({ possibleFields: event.target.checked })} />
          <span>With a field: also show scholarships with no recorded fields</span></label>
        <label><input type="checkbox" checked={filters.hidePast} onChange={event => onChange({ hidePast: event.target.checked })} />
          <span>Hide past deadlines</span></label>
      </div>
      <p className="filter-help">Search looks in titles, schemes, descriptions and funding notes. Use "quotes" for a phrase and -word to leave a word out. Study country is where you study, not your nationality.</p>
      {schemesFailed && <p className="filter-error" role="alert">Scheme choices could not load. <button className="text-button" type="button" onClick={onRetry}>Retry</button></p>}
    </div>
  </div>
}

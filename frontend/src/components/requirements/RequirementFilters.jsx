const filters = [
  ['all', 'All'], ['confirmed', 'Confirmed'], ['unclear', 'Unclear'], ['missing', 'Missing'],
]

export default function RequirementFilters({ active, onChange, counts }) {
  return <div className="filter-list" role="group" aria-label="Filter requirements by status">{filters.map(([value, label]) => <button className={`filter-button ${active === value ? 'filter-active' : ''}`} type="button" aria-pressed={active === value} key={value} onClick={() => onChange(value)}>{label}<span>{counts[value]}</span></button>)}</div>
}

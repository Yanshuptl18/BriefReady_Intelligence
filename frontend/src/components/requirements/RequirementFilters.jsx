const filters = ['All', 'Confirmed', 'Unclear', 'Missing']

export default function RequirementFilters({ active, onChange, counts }) {
  return <div className="filter-list" role="group" aria-label="Filter requirements by status">{filters.map((filter) => <button className={`filter-button ${active === filter ? 'filter-active' : ''}`} type="button" aria-pressed={active === filter} key={filter} onClick={() => onChange(filter)}>{filter}<span>{counts[filter]}</span></button>)}</div>
}

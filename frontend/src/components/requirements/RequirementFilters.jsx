import Button from '../common/Button.jsx'

const filters = [
  ['all', 'All'], ['confirmed', 'Confirmed'], ['unclear', 'Unclear'], ['missing', 'Missing'],
]

export default function RequirementFilters({
  active,
  onChange,
  counts,
  searchQuery = '',
  onSearchChange,
  categoryFilter = 'all',
  onCategoryChange,
  categories = [],
  reviewFilter = 'all',
  onReviewFilterChange,
  hasActiveFilters = false,
  onClearAllFilters,
}) {
  return (
    <div className="req-filters-toolbar">
      <div className="filter-list" role="group" aria-label="Filter requirements by status">
        {filters.map(([value, label]) => (
          <button
            className={`filter-button ${active === value ? 'filter-active' : ''}`.trim()}
            type="button"
            aria-pressed={active === value}
            key={value}
            onClick={() => onChange(value)}
          >
            {label}<span>{counts[value]}</span>
          </button>
        ))}
      </div>

      {onSearchChange && (
        <div className="req-advanced-filters">
          <div className="req-search-wrap">
            <label className="sr-only" htmlFor="requirement-search">Search requirements</label>
            <input
              id="requirement-search"
              name="requirement_search"
              type="search"
              className="req-search-input"
              value={searchQuery}
              onChange={(event) => onSearchChange(event.target.value)}
              placeholder="Search requirement title, wording, or quote…"
              aria-label="Search requirements"
            />
          </div>
          {onCategoryChange && (
            <>
              <label className="sr-only" htmlFor="requirement-category-filter">Filter by category</label>
              <select
                id="requirement-category-filter"
                name="category_filter"
                className="req-filter-select"
                aria-label="Filter by category"
                value={categoryFilter}
                onChange={(event) => onCategoryChange(event.target.value)}
              >
                <option value="all">All categories</option>
                {categories.map(([value, label]) => (
                  <option key={value} value={value}>{label}</option>
                ))}
              </select>
            </>
          )}
          {onReviewFilterChange && (
            <>
              <label className="sr-only" htmlFor="requirement-review-filter">Filter by review state</label>
              <select
                id="requirement-review-filter"
                name="review_filter"
                className="req-filter-select"
                aria-label="Filter by review state"
                value={reviewFilter}
                onChange={(event) => onReviewFilterChange(event.target.value)}
              >
                <option value="all">All review states</option>
                <option value="unreviewed">Unreviewed</option>
                <option value="flagged">Human review flagged</option>
                <option value="accepted">Accepted</option>
                <option value="clarification">Clarification needed</option>
                <option value="rejected">Rejected</option>
                <option value="edited">Edited wording</option>
              </select>
            </>
          )}
          {hasActiveFilters && onClearAllFilters && (
            <Button type="button" variant="quiet" size="sm" className="clear-filters-btn" onClick={onClearAllFilters}>
              Clear filters
            </Button>
          )}
        </div>
      )}
    </div>
  )
}

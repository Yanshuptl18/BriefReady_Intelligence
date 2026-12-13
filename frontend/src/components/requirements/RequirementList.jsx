import { useMemo, useState } from 'react'
import Button from '../common/Button.jsx'
import EmptyState from '../common/EmptyState.jsx'
import SectionHeader from '../common/SectionHeader.jsx'
import RequirementCard from './RequirementCard.jsx'
import RequirementFilters from './RequirementFilters.jsx'
import { getReviewedRequirement, summarizeReviews } from '../../utils/requirementReview.js'

const categoryNames = {
  functional: 'Functional',
  non_functional: 'Non-functional',
  integration: 'Integration',
  constraint: 'Constraint',
  platform: 'Platform',
  project_objective: 'Objective',
  user_role: 'User role',
  unclear: 'Unclear scope',
  timeline: 'Timeline',
  budget: 'Budget',
  deliverable: 'Deliverable',
  dependency_assumption: 'Dependency / risk',
  missing_information: 'Missing info',
}

export default function RequirementList({
  requirements,
  reviews = {},
  onReviewChange,
  onResetAllReviews,
  highlightedTarget = null,
  onHighlightTarget,
}) {
  const [activeFilter, setActiveFilter] = useState('all')
  const [searchQuery, setSearchQuery] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('all')
  const [reviewFilter, setReviewFilter] = useState('all')

  const counts = useMemo(() => requirements.reduce((total, item) => {
    total.all += 1
    if (Object.hasOwn(total, item.status)) total[item.status] += 1
    return total
  }, { all: 0, confirmed: 0, unclear: 0, missing: 0 }), [requirements])
  const categories = useMemo(() => {
    const present = Array.from(new Set(requirements.map((item) => item.category).filter(Boolean)))
    return present.map((value) => [value, categoryNames[value] || value])
  }, [requirements])
  const reviewSummary = useMemo(() => summarizeReviews(requirements, reviews), [requirements, reviews])

  const normalizedQuery = searchQuery.trim().toLowerCase()
  const hasActiveFilters = Boolean(
    activeFilter !== 'all' || normalizedQuery || categoryFilter !== 'all' || reviewFilter !== 'all',
  )

  const visibleRequirements = useMemo(() => requirements.filter((item) => {
    if (activeFilter !== 'all' && item.status !== activeFilter) return false
    if (categoryFilter !== 'all' && item.category !== categoryFilter) return false
    const reviewed = getReviewedRequirement(item, reviews[item.id])
    if (reviewFilter === 'unreviewed' && reviewed.hasReview) return false
    if (reviewFilter === 'flagged' && !item.needs_human_review) return false
    if (reviewFilter === 'edited' && !reviewed.edited) return false
    if (['accepted', 'clarification', 'rejected'].includes(reviewFilter) && reviewed.decision !== reviewFilter) return false
    if (normalizedQuery) {
      const haystack = [
        reviewed.title,
        reviewed.description,
        item.title,
        item.description,
        item.evidence_quote,
        item.verification_explanation,
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase()
      if (!haystack.includes(normalizedQuery)) return false
    }
    return true
  }), [requirements, reviews, activeFilter, categoryFilter, reviewFilter, normalizedQuery])

  function clearAllFilters() {
    setActiveFilter('all')
    setSearchQuery('')
    setCategoryFilter('all')
    setReviewFilter('all')
  }

  return (
    <section className="requirements-section" aria-labelledby="requirements-title">
      <div className="section-title-row">
        <SectionHeader
          eyebrow="EVIDENCE REVIEW"
          title="Requirements"
          titleId="requirements-title"
          headingLevel={3}
          subtitle="Requirement status, evidence verification, and your review decisions remain separate."
        />
        <RequirementFilters
          active={activeFilter}
          onChange={setActiveFilter}
          counts={counts}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          categoryFilter={categoryFilter}
          onCategoryChange={setCategoryFilter}
          categories={categories}
          reviewFilter={reviewFilter}
          onReviewFilterChange={setReviewFilter}
          hasActiveFilters={hasActiveFilters}
          onClearAllFilters={clearAllFilters}
        />
      </div>

      {hasActiveFilters && requirements.length > 0 && (
        <p className="filter-result-count" role="status" aria-live="polite">
          Showing {visibleRequirements.length} of {requirements.length} requirements
        </p>
      )}

      {onReviewChange && requirements.length > 0 && (
        <div className="review-summary-bar" role="status" aria-live="polite">
          <span>
            <strong>Review progress:</strong> {reviewSummary.reviewedCount} of {reviewSummary.total} reviewed
            {reviewSummary.reviewedCount > 0 && ` · ${reviewSummary.accepted} accepted, ${reviewSummary.clarification} clarification, ${reviewSummary.rejected} rejected, ${reviewSummary.edited} edited`}
          </span>
          {reviewSummary.reviewedCount > 0 && onResetAllReviews && (
            <Button type="button" variant="quiet" size="sm" onClick={onResetAllReviews}>
              Reset all reviews
            </Button>
          )}
        </div>
      )}

      {visibleRequirements.length ? (
        <div className="requirement-list">
          {visibleRequirements.map((item) => {
            const conflictGroup = item.id.startsWith('conflict-')
              ? item.id.replace(/-[12]$/, '')
              : `category:${item.category || 'general'}`
            const conflictingQuotes = item.verification_outcome === 'contradicted'
              ? requirements
                  .filter((candidate) => {
                    if (candidate.verification_outcome !== 'contradicted') return false
                    const candidateGroup = candidate.id.startsWith('conflict-')
                      ? candidate.id.replace(/-[12]$/, '')
                      : `category:${candidate.category || 'general'}`
                    return candidateGroup === conflictGroup
                  })
                  .map((candidate) => candidate.evidence_quote)
              : []
            const primaryQuote = conflictingQuotes.find(Boolean) || item.evidence_quote || ''
            const spans = Array.isArray(item.evidence_spans) ? item.evidence_spans : []
            return (
              <RequirementCard
                key={item.id}
                requirement={item}
                conflictingQuotes={conflictingQuotes}
                review={reviews[item.id]}
                onReviewChange={onReviewChange}
                isHighlighted={Boolean(
                  highlightedTarget && (
                    highlightedTarget.requirementId === item.id
                    || (primaryQuote && highlightedTarget.quote === primaryQuote)
                  ),
                )}
                onHighlightTarget={onHighlightTarget}
                highlightPayload={primaryQuote || spans.length ? { requirementId: item.id, quote: primaryQuote, spans } : null}
              />
            )
          })}
        </div>
      ) : (
        <div className="empty-filter-wrapper">
          <EmptyState
            headingLevel={4}
            title="No requirements match these filters"
            text="Try clearing search keywords or switching category, status, or review filters."
            actions={hasActiveFilters ? (
              <Button type="button" variant="primary" size="sm" onClick={clearAllFilters}>
                Clear all filters
              </Button>
            ) : null}
          />
        </div>
      )}
    </section>
  )
}

import { useMemo, useState } from 'react'
import RequirementCard from './RequirementCard.jsx'
import RequirementFilters from './RequirementFilters.jsx'
import EmptyState from '../common/EmptyState.jsx'
import { summarizeReviews } from '../../utils/requirementReview.js'

export default function RequirementList({
  requirements,
  reviews = {},
  onReviewChange,
  onResetAllReviews,
  highlightedQuote = '',
  onHighlightQuote,
}) {
  const [activeFilter, setActiveFilter] = useState('all')
  const counts = useMemo(() => requirements.reduce((total, item) => {
    total.all += 1
    if (Object.hasOwn(total, item.status)) total[item.status] += 1
    return total
  }, { all: 0, confirmed: 0, unclear: 0, missing: 0 }), [requirements])
  const reviewSummary = useMemo(() => summarizeReviews(requirements, reviews), [requirements, reviews])
  const visibleRequirements = activeFilter === 'all' ? requirements : requirements.filter((item) => item.status === activeFilter)

  return (
    <section className="requirements-section" aria-labelledby="requirements-title">
      <div className="section-title-row">
        <div>
          <p className="eyebrow">EVIDENCE REVIEW</p>
          <h3 id="requirements-title">Requirements</h3>
          <p>Requirement status, evidence verification, and your review decisions are kept separate.</p>
        </div>
        <RequirementFilters active={activeFilter} onChange={setActiveFilter} counts={counts} />
      </div>

      {onReviewChange && requirements.length > 0 && (
        <div className="review-summary-bar" role="status" aria-live="polite">
          <span>
            <strong>Review progress:</strong> {reviewSummary.reviewedCount} of {reviewSummary.total} reviewed
            {reviewSummary.reviewedCount > 0 && ` (${reviewSummary.accepted} accepted, ${reviewSummary.clarification} clarification, ${reviewSummary.rejected} rejected, ${reviewSummary.edited} edited)`}
          </span>
          {reviewSummary.reviewedCount > 0 && onResetAllReviews && (
            <button type="button" className="reset-brief-link" onClick={onResetAllReviews}>
              Reset all reviews
            </button>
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
            return (
              <RequirementCard
                key={item.id}
                requirement={item}
                conflictingQuotes={conflictingQuotes}
                review={reviews[item.id]}
                onReviewChange={onReviewChange}
                isHighlighted={Boolean(highlightedQuote && primaryQuote && highlightedQuote === primaryQuote)}
                onHighlightQuote={onHighlightQuote}
              />
            )
          })}
        </div>
      ) : (
        <EmptyState title="No requirements in this filter" text="Choose another status or review all requirements." />
      )}
    </section>
  )
}

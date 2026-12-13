import { useEffect, useState } from 'react'
import Badge from '../common/Badge.jsx'
import { getReviewedRequirement } from '../../utils/requirementReview.js'

const statusLabels = { confirmed: 'Confirmed', unclear: 'Unclear', missing: 'Missing' }
const categoryLabels = {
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
const outcomeLabels = {
  supported: 'Supported', partially_supported: 'Partially supported',
  contradicted: 'Contradicted', insufficient_evidence: 'Insufficient evidence',
}
const outcomeTone = { supported: 'supported', partially_supported: 'partial', contradicted: 'contradicted', insufficient_evidence: 'insufficient' }
const reviewLabels = { accepted: 'Accepted', clarification: 'Clarification needed', rejected: 'Rejected' }
const reviewTones = { accepted: 'confirmed', clarification: 'unclear', rejected: 'contradicted' }
const qualityLabels = {
  performance_response_time: 'Performance / response time',
  security_privacy: 'Security / privacy',
  reliability_fault_tolerance: 'Reliability / fault tolerance',
  availability_uptime: 'Availability / uptime',
  scalability_capacity: 'Scalability / capacity',
  usability_ux: 'Usability / user experience',
  accessibility: 'Accessibility',
  compatibility_interoperability: 'Compatibility / interoperability',
  maintainability_extensibility: 'Maintainability / extensibility',
  compliance_auditability: 'Compliance / auditability',
}

export default function RequirementCard({
  requirement,
  conflictingQuotes = [],
  review,
  onReviewChange,
  isHighlighted = false,
  onHighlightTarget,
  highlightPayload = null,
  onHighlightQuote,
}) {
  const status = requirement.status
  const outcome = requirement.verification_outcome
  const contradicted = outcome === 'contradicted'
  const spanQuotes = Array.isArray(requirement.evidence_spans) && requirement.evidence_spans.length > 1
    ? requirement.evidence_spans.map((span) => span.quote).filter(Boolean)
    : []
  const quotes = contradicted
    ? (conflictingQuotes.filter(Boolean).length ? conflictingQuotes.filter(Boolean) : spanQuotes.length ? spanQuotes : [requirement.evidence_quote].filter(Boolean))
    : (spanQuotes.length ? spanQuotes : [requirement.evidence_quote].filter(Boolean))
  const evidenceLabel = contradicted
    ? (quotes.length ? 'CONFLICTING SOURCE STATEMENTS' : 'CONFLICT — SOURCE EVIDENCE UNAVAILABLE')
    : requirement.evidence_quote
      ? (requirement.evidence_match_type && requirement.evidence_match_type !== 'none'
          ? `SOURCE QUOTE · ${requirement.evidence_match_type}${spanQuotes.length > 1 ? ` · ${spanQuotes.length} spans` : ''}`
          : 'SOURCE STATEMENT')
      : status === 'missing' ? 'NOT SPECIFIED IN REQUEST' : 'NO VERIFIED SOURCE QUOTE'

  const reviewed = getReviewedRequirement(requirement, review)
  const [editing, setEditing] = useState(false)
  const [draftTitle, setDraftTitle] = useState(reviewed.title)
  const [draftDescription, setDraftDescription] = useState(reviewed.description)
  const [editError, setEditError] = useState('')

  useEffect(() => {
    setDraftTitle(reviewed.title)
    setDraftDescription(reviewed.description)
    setEditing(false)
    setEditError('')
  }, [requirement.id, reviewed.title, reviewed.description])

  function setDecision(decision) {
    if (!onReviewChange) return
    const nextDecision = reviewed.decision === decision ? null : decision
    onReviewChange(requirement.id, {
      decision: nextDecision,
      title: reviewed.edited ? reviewed.title : undefined,
      description: reviewed.edited ? reviewed.description : undefined,
    })
  }

  function saveEdit(event) {
    event.preventDefault()
    if (!draftTitle.trim() || !draftDescription.trim()) {
      setEditError('Both title and description are required.')
      return
    }
    onReviewChange?.(requirement.id, {
      decision: reviewed.decision || 'accepted',
      title: draftTitle.trim(),
      description: draftDescription.trim(),
    })
    setEditing(false)
    setEditError('')
  }

  function resetReview() {
    setEditing(false)
    setEditError('')
    onReviewChange?.(requirement.id, null)
  }

  const primaryQuote = quotes[0] || ''
  const accentTone = contradicted
    ? 'contradicted'
    : outcome === 'partially_supported' || status === 'unclear'
      ? 'unclear'
      : status === 'confirmed'
        ? 'confirmed'
        : 'missing'

  return (
    <article
      className={`requirement-card req-card-${accentTone} ${reviewed.decision === 'rejected' ? 'requirement-rejected' : ''} ${isHighlighted ? 'requirement-highlighted' : ''}`.trim()}
    >
      <div className="requirement-main">
        <div className="requirement-title-row">
          <h4>{reviewed.title}</h4>
          <div className="requirement-primary-badges">
            <Badge tone={status}>{statusLabels[status] || status}</Badge>
            <Badge tone={outcomeTone[outcome]}>{outcomeLabels[outcome] || outcome}</Badge>
          </div>
        </div>
        <p className="requirement-description">{reviewed.description}</p>

        <div className="requirement-meta-strip">
          {requirement.category && (
            <span className="requirement-category-tag">{categoryLabels[requirement.category] || requirement.category}</span>
          )}
          {requirement.non_functional_attribute && (
            <span className="requirement-category-tag">{qualityLabels[requirement.non_functional_attribute] || 'Non-functional quality'}</span>
          )}
          {requirement.needs_human_review && <Badge tone="review">Human review</Badge>}
          {reviewed.decision && <Badge tone={reviewTones[reviewed.decision]}>{reviewLabels[reviewed.decision]}</Badge>}
          {reviewed.edited && <Badge tone="ai">Edited</Badge>}
          {requirement.confidence != null && (
            <span className="confidence-note">Confidence {Number(requirement.confidence).toFixed(2)} (uncalibrated)</span>
          )}
        </div>

        {reviewed.edited && (
          <div className="original-extracted-note" role="region" aria-label="Edited versus original extracted wording comparison">
            <div className="comparison-row">
              <span className="comparison-label">Active reviewed wording:</span>{' '}
              <span>{reviewed.title} — {reviewed.description}</span>
            </div>
            <div className="comparison-row comparison-original">
              <strong>Original extracted wording:</strong> {requirement.title} — {requirement.description}
            </div>
          </div>
        )}

        {requirement.verification_explanation && <p className="requirement-explanation">{requirement.verification_explanation}</p>}

        {editing && (
          <form className="req-edit-form" onSubmit={saveEdit}>
            <label htmlFor={`req-title-${requirement.id}`}>
              <span>Reviewed title</span>
              <input
                id={`req-title-${requirement.id}`}
                name={`req-title-${requirement.id}`}
                type="text"
                maxLength={180}
                value={draftTitle}
                onChange={(e) => { setDraftTitle(e.target.value); setEditError('') }}
              />
            </label>
            <label htmlFor={`req-desc-${requirement.id}`}>
              <span>Reviewed description</span>
              <textarea
                id={`req-desc-${requirement.id}`}
                name={`req-desc-${requirement.id}`}
                rows={3}
                maxLength={1200}
                value={draftDescription}
                onChange={(e) => { setDraftDescription(e.target.value); setEditError('') }}
              />
            </label>
            {editError && <p className="validation-message" role="alert">{editError}</p>}
            <div className="req-edit-actions">
              <button type="button" className="review-btn" onClick={() => { setEditing(false); setEditError('') }}>Cancel</button>
              <button type="submit" className="review-btn review-btn-primary">Save edit</button>
            </div>
          </form>
        )}

        {onReviewChange && (
          <div className="review-actions" role="group" aria-label={`Review actions for ${reviewed.title}`}>
            <button
              type="button"
              className={`review-btn ${reviewed.decision === 'accepted' ? 'review-active-accept' : ''}`}
              aria-pressed={reviewed.decision === 'accepted'}
              onClick={() => setDecision('accepted')}
            >
              Accept
            </button>
            <button
              type="button"
              className={`review-btn ${reviewed.decision === 'clarification' ? 'review-active-clarify' : ''}`}
              aria-pressed={reviewed.decision === 'clarification'}
              onClick={() => setDecision('clarification')}
            >
              Needs clarification
            </button>
            <button
              type="button"
              className={`review-btn ${reviewed.decision === 'rejected' ? 'review-active-reject' : ''}`}
              aria-pressed={reviewed.decision === 'rejected'}
              onClick={() => setDecision('rejected')}
            >
              Reject
            </button>
            {!editing && (
              <button
                type="button"
                className="review-btn"
                onClick={() => { setDraftTitle(reviewed.title); setDraftDescription(reviewed.description); setEditing(true) }}
              >
                Edit wording
              </button>
            )}
            {reviewed.hasReview && (
              <button type="button" className="review-btn review-btn-reset" onClick={resetReview}>
                Reset review
              </button>
            )}
            {(onHighlightTarget || onHighlightQuote) && primaryQuote && (
              <button
                type="button"
                className={`review-btn review-btn-source ${isHighlighted ? 'review-active-source' : ''}`}
                aria-pressed={isHighlighted}
                onClick={() => {
                  if (onHighlightTarget) {
                    onHighlightTarget(isHighlighted ? null : (highlightPayload || {
                      requirementId: requirement.id,
                      quote: primaryQuote,
                      spans: requirement.evidence_spans || [],
                    }))
                  } else if (onHighlightQuote) {
                    onHighlightQuote(isHighlighted ? '' : primaryQuote)
                  }
                }}
              >
                {isHighlighted ? 'Clear highlight' : 'Show in source'}
              </button>
            )}
          </div>
        )}
      </div>

      <div className={`evidence-box ${contradicted ? 'evidence-contradicted' : requirement.evidence_quote ? '' : 'evidence-missing'}`}>
        <span className="evidence-label">{evidenceLabel}</span>
        {quotes.length
          ? quotes.map((quote, index) => <blockquote key={`${index}-${quote}`}>“{quote}”</blockquote>)
          : <p>{contradicted ? 'The analysis identified conflicting directions, but could not verify the source wording.' : status === 'missing' ? 'This detail was not provided in the original request.' : 'No verified supporting quote is available for this requirement.'}</p>}
      </div>
    </article>
  )
}

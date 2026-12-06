import Badge from '../common/Badge.jsx'

const statusLabels = { confirmed: 'Confirmed', unclear: 'Unclear', missing: 'Missing' }
const outcomeLabels = {
  supported: 'Supported', partially_supported: 'Partially supported',
  contradicted: 'Contradicted', insufficient_evidence: 'Insufficient evidence',
}
const outcomeTone = { supported: 'supported', partially_supported: 'partial', contradicted: 'contradicted', insufficient_evidence: 'insufficient' }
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

export default function RequirementCard({ requirement, conflictingQuotes = [] }) {
  const status = requirement.status
  const outcome = requirement.verification_outcome
  const contradicted = outcome === 'contradicted'
  const quotes = contradicted ? conflictingQuotes.filter(Boolean) : [requirement.evidence_quote].filter(Boolean)
  const evidenceLabel = contradicted
    ? (quotes.length ? 'CONFLICTING SOURCE STATEMENTS' : 'CONFLICT — SOURCE EVIDENCE UNAVAILABLE')
    : requirement.evidence_quote
      ? (requirement.evidence_match_type && requirement.evidence_match_type !== 'none' ? `SOURCE QUOTE · ${requirement.evidence_match_type}` : 'SOURCE STATEMENT')
      : status === 'missing' ? 'NOT SPECIFIED IN REQUEST' : 'NO VERIFIED SOURCE QUOTE'
  return (
    <article className="requirement-card">
      <div className="requirement-main">
        <div className="requirement-title-row"><h4>{requirement.title}</h4><Badge tone={status}>{statusLabels[status] || status}</Badge>{requirement.needs_human_review && <Badge tone="review">Human review</Badge>}</div>
        <p>{requirement.description}</p>
        {requirement.non_functional_attribute && <p className="quality-attribute"><strong>Quality area:</strong> {qualityLabels[requirement.non_functional_attribute] || 'Non-functional quality'}</p>}
        <div className="verification-row"><span className="verification-label">Evidence verification</span><Badge tone={outcomeTone[outcome]}>{outcomeLabels[outcome] || outcome}</Badge></div>
        {requirement.verification_explanation && <p className="requirement-explanation">{requirement.verification_explanation}</p>}
        {requirement.confidence != null && <p className="confidence-note">Model confidence estimate: {Number(requirement.confidence).toFixed(2)} · uncalibrated</p>}
      </div>
      <div className={`evidence-box ${requirement.evidence_quote ? '' : 'evidence-missing'}`}>
        <span className="evidence-label">{evidenceLabel}</span>
        {quotes.length ? quotes.map((quote, index) => <blockquote key={`${index}-${quote}`}>“{quote}”</blockquote>) : <p>{contradicted ? 'The analysis identified conflicting directions, but could not verify the source wording.' : status === 'missing' ? 'This detail was not provided in the original request.' : 'No verified supporting quote is available for this requirement.'}</p>}
      </div>
    </article>
  )
}

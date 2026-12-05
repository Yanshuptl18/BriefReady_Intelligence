import Badge from '../common/Badge.jsx'

const statusLabels = { confirmed: 'Confirmed', unclear: 'Unclear', missing: 'Missing' }
const outcomeLabels = {
  supported: 'Supported', partially_supported: 'Partially supported',
  contradicted: 'Contradicted', insufficient_evidence: 'Insufficient evidence',
}
const outcomeTone = { supported: 'supported', partially_supported: 'partial', contradicted: 'contradicted', insufficient_evidence: 'insufficient' }

export default function RequirementCard({ requirement }) {
  const status = requirement.status
  const outcome = requirement.verification_outcome
  return (
    <article className="requirement-card">
      <div className="requirement-main">
        <div className="requirement-title-row"><h4>{requirement.title}</h4><Badge tone={status}>{statusLabels[status] || status}</Badge>{requirement.needs_human_review && <Badge tone="review">Human review</Badge>}</div>
        <p>{requirement.description}</p>
        <div className="verification-row"><span className="verification-label">Evidence verification</span><Badge tone={outcomeTone[outcome]}>{outcomeLabels[outcome] || outcome}</Badge></div>
        {requirement.verification_explanation && <p className="requirement-explanation">{requirement.verification_explanation}</p>}
        {requirement.confidence != null && <p className="confidence-note">Model confidence estimate: {Number(requirement.confidence).toFixed(2)} · uncalibrated</p>}
      </div>
      <div className={`evidence-box ${requirement.evidence_quote ? '' : 'evidence-missing'}`}>
        <span className="evidence-label">{requirement.evidence_quote ? `SOURCE QUOTE · ${requirement.evidence_match_type || 'verified'}` : 'NO VERIFIED SOURCE QUOTE'}</span>
        {requirement.evidence_quote ? <blockquote>“{requirement.evidence_quote}”</blockquote> : <p>No verified supporting quote is available for this requirement.</p>}
      </div>
    </article>
  )
}

import Badge from '../common/Badge.jsx'

const statusTone = { Confirmed: 'confirmed', Unclear: 'unclear', Missing: 'missing' }
const outcomeTone = { Supported: 'supported', 'Partially supported': 'partial', Contradicted: 'contradicted', 'Insufficient evidence': 'insufficient' }

export default function RequirementCard({ requirement }) {
  return (
    <article className="requirement-card">
      <div className="requirement-main">
        <div className="requirement-title-row"><h4>{requirement.name}</h4><Badge tone={statusTone[requirement.status]}>{requirement.status}</Badge></div>
        <p>{requirement.description}</p>
        <div className="verification-row"><span className="verification-label">Evidence verification</span><Badge tone={outcomeTone[requirement.verificationOutcome]}>{requirement.verificationOutcome}</Badge></div>
        {requirement.explanation && <p className="requirement-explanation">{requirement.explanation}</p>}
      </div>
      <div className={`evidence-box ${requirement.evidence ? '' : 'evidence-missing'}`}>
        <span className="evidence-label">{requirement.evidence ? 'ORIGINAL EVIDENCE' : 'NO SOURCE EVIDENCE'}</span>
        {requirement.evidence ? <blockquote>“{requirement.evidence}”</blockquote> : <p>No supporting quote: this decision was not specified in the sample request.</p>}
      </div>
    </article>
  )
}

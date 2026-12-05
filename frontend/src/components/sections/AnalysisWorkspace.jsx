import { forwardRef, useState } from 'react'
import Badge from '../common/Badge.jsx'
import Button from '../common/Button.jsx'
import RequirementList from '../requirements/RequirementList.jsx'
import ClarificationQuestions from '../questions/ClarificationQuestions.jsx'
import DeliverablesChecklist from '../checklist/DeliverablesChecklist.jsx'
import ProjectBrief from '../brief/ProjectBrief.jsx'

const AnalysisWorkspace = forwardRef(function AnalysisWorkspace({ analysis, onStartNew }, ref) {
  const [completed, setCompleted] = useState([])
  const confirmedCount = analysis.requirements.filter((item) => item.status === 'Confirmed').length
  const unclearCount = analysis.requirements.filter((item) => item.status === 'Unclear').length
  const missingCount = analysis.requirements.filter((item) => item.status === 'Missing').length

  return (
    <section className="analysis-section page-width" id="analysis-results" ref={ref} aria-labelledby="analysis-title">
      <div className="analysis-title-row">
        <div><p className="eyebrow">REVIEW WORKSPACE</p><h2 id="analysis-title">Your brief, before the build.</h2><p className="analysis-subtitle">Review each statement against the original request before treating it as project scope.</p></div>
        <div className="analysis-actions"><Badge tone="demo">{analysis.label}</Badge><Button variant="quiet" onClick={onStartNew}>Start new analysis <span aria-hidden="true">↗</span></Button></div>
      </div>
      <div className="demo-notice" role="note"><span className="notice-icon" aria-hidden="true">i</span><p><strong>Demonstration data only.</strong> This preview uses the built-in clothing-store example, regardless of the text or domain selected above. Your request was not sent to an AI service or used to generate these results.</p></div>
      <div className="overview-grid" aria-label="Requirement overview">
        <OverviewCard label="Requirements reviewed" value={analysis.requirements.length} note={`${analysis.domain} sample`} tone="neutral" />
        <OverviewCard label="Confirmed" value={confirmedCount} note="Supported by the sample request" tone="confirmed" />
        <OverviewCard label="Unclear" value={unclearCount} note="Needs a more specific answer" tone="unclear" />
        <OverviewCard label="Missing" value={missingCount} note="Not specified in the request" tone="missing" />
      </div>
      <div className="source-card">
        <div className="source-heading"><div><span className="step-chip source-chip">SOURCE</span><h3>Original sample request</h3></div><span className="source-lock">Bundled example</span></div>
        <blockquote>{analysis.sourceRequest}</blockquote>
      </div>
      <RequirementList requirements={analysis.requirements} />
      <div className="decision-grid"><ClarificationQuestions questions={analysis.questions} /><DeliverablesChecklist items={analysis.deliverables} completed={completed} onChange={setCompleted} /></div>
      <ProjectBrief brief={analysis.brief} onStartNew={onStartNew} />
    </section>
  )
})

function OverviewCard({ label, value, note, tone }) {
  const icon = { confirmed: '✓', unclear: '…', missing: '—', neutral: '◌' }[tone]
  return <article className={`overview-card overview-${tone}`}><div className="overview-top"><span>{label}</span><span className="overview-icon" aria-hidden="true">{icon}</span></div><strong>{value}</strong><small>{note}</small></article>
}

export default AnalysisWorkspace

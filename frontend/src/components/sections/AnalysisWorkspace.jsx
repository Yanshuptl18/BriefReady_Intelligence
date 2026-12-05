import { forwardRef, useState } from 'react'
import Badge from '../common/Badge.jsx'
import Button from '../common/Button.jsx'
import RequirementList from '../requirements/RequirementList.jsx'
import ClarificationQuestions from '../questions/ClarificationQuestions.jsx'
import DeliverablesChecklist from '../checklist/DeliverablesChecklist.jsx'
import ProjectBrief from '../brief/ProjectBrief.jsx'

const domainNames = {
  web_development: 'Web Development',
  mobile_applications: 'Mobile Applications',
  ai_data_science: 'AI / Data Science',
}
const modeInfo = {
  ai: { label: 'AI analysis', tone: 'ai', message: 'AI-assisted extraction was used. Review the source evidence and any uncertainty flags.' },
  fallback: { label: 'Local fallback', tone: 'fallback', message: 'Deterministic local analysis was used. It can miss context and is not as semantically accurate as LLM analysis.' },
  demo: { label: 'Demonstration data', tone: 'demo', message: 'This is pre-authored demonstration data, not an analysis of the submitted request.' },
}

const AnalysisWorkspace = forwardRef(function AnalysisWorkspace({ analysis, sourceRequest, onStartNew, onBriefDirtyChange }, ref) {
  const [completed, setCompleted] = useState(() => new Set())
  const [editableBrief, setEditableBrief] = useState(() => ({ ...analysis.project_brief }))
  const confirmedCount = analysis.requirements.filter((item) => item.status === 'confirmed').length
  const unclearCount = analysis.requirements.filter((item) => item.status === 'unclear').length
  const missingCount = analysis.requirements.filter((item) => item.status === 'missing').length
  const mode = modeInfo[analysis.execution_mode] || modeInfo.demo
  const modeWarning = analysis.mode_warning
  const requirementTitles = new Map(analysis.requirements.map((item) => [item.id, item.title]))

  function saveBrief(nextBrief) {
    setEditableBrief({ ...nextBrief })
  }

  return (
    <section className="analysis-section page-width" id="analysis-results" ref={ref} aria-labelledby="analysis-title">
      <div className="analysis-title-row">
        <div><p className="eyebrow">REVIEW WORKSPACE</p><h2 id="analysis-title">Your brief, before the build.</h2><p className="analysis-subtitle">Review each statement against the original request before treating it as project scope.</p></div>
        <div className="analysis-actions"><Badge tone={mode.tone}>{mode.label}</Badge><Button variant="quiet" onClick={onStartNew}>Start new analysis <span aria-hidden="true">↗</span></Button></div>
      </div>
      <div className={`execution-notice execution-${mode.tone}`} role="status">
        <div><strong>{mode.message}</strong>{analysis.summary && <p>{analysis.summary}</p>}{modeWarning && <p className="mode-warning">{modeWarning}</p>}</div>
        <span className="verification-mode">Verification: {analysis.verification_mode}</span>
      </div>
      <div className="overview-grid" aria-label="Requirement overview">
        <OverviewCard label="Requirements reviewed" value={analysis.requirements.length} note={domainNames[analysis.domain] || analysis.domain} tone="neutral" />
        <OverviewCard label="Confirmed" value={confirmedCount} note="Supported scope" tone="confirmed" />
        <OverviewCard label="Unclear" value={unclearCount} note="Needs a more specific answer" tone="unclear" />
        <OverviewCard label="Missing" value={missingCount} note="Not specified in the request" tone="missing" />
      </div>
      <div className="source-card">
        <div className="source-heading"><div><span className="step-chip source-chip">SOURCE</span><h3>Original client request</h3></div><span className="source-lock">Sent to configured backend</span></div>
        <blockquote>{sourceRequest}</blockquote>
      </div>
      <RequirementList requirements={analysis.requirements} />
      <div className="decision-grid">
        <ClarificationQuestions questions={analysis.clarification_questions} requirements={analysis.requirements} />
        <DeliverablesChecklist items={analysis.deliverables} completed={completed} onChange={setCompleted} requirements={analysis.requirements} />
      </div>
      <ProjectBrief
        brief={editableBrief}
        originalBrief={analysis.project_brief}
        domain={domainNames[analysis.domain] || analysis.domain}
        executionMode={analysis.execution_mode}
        requirements={analysis.requirements}
        requirementTitles={requirementTitles}
        onSaveBrief={saveBrief}
        onStartNew={onStartNew}
        onDirtyChange={onBriefDirtyChange}
      />
    </section>
  )
})

function OverviewCard({ label, value, note, tone }) {
  const icon = { confirmed: '✓', unclear: '…', missing: '—', neutral: '◌' }[tone]
  return <article className={`overview-card overview-${tone}`}><div className="overview-top"><span>{label}</span><span className="overview-icon" aria-hidden="true">{icon}</span></div><strong>{value}</strong><small>{note}</small></article>
}

export default AnalysisWorkspace

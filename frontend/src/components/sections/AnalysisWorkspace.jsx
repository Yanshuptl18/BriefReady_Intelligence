import { forwardRef, useMemo, useState } from 'react'
import Badge from '../common/Badge.jsx'
import Button from '../common/Button.jsx'
import RequirementList from '../requirements/RequirementList.jsx'
import ClarificationQuestions from '../questions/ClarificationQuestions.jsx'
import DeliverablesChecklist from '../checklist/DeliverablesChecklist.jsx'
import ProjectBrief from '../brief/ProjectBrief.jsx'
import { applyReviewsToBrief, summarizeReviews } from '../../utils/requirementReview.js'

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

function renderSourceWithHighlight(sourceText, quote) {
  if (!quote || !sourceText) return sourceText
  const index = sourceText.indexOf(quote)
  if (index === -1) return sourceText
  return (
    <>
      {sourceText.slice(0, index)}
      <mark className="source-highlight">{sourceText.slice(index, index + quote.length)}</mark>
      {sourceText.slice(index + quote.length)}
    </>
  )
}

const AnalysisWorkspace = forwardRef(function AnalysisWorkspace({ analysis, sourceRequest, onStartNew, onBriefDirtyChange }, ref) {
  const [completed, setCompleted] = useState(() => new Set())
  const [requirementReviews, setRequirementReviews] = useState({})
  const [highlightedQuote, setHighlightedQuote] = useState('')
  const [manualBrief, setManualBrief] = useState(null)
  const [hasManualBriefEdits, setHasManualBriefEdits] = useState(false)

  const reviewedBrief = useMemo(
    () => applyReviewsToBrief(
      analysis.project_brief,
      analysis.requirements,
      analysis.deliverables,
      analysis.clarification_questions,
      requirementReviews,
    ),
    [analysis, requirementReviews],
  )
  const reviewSummary = useMemo(
    () => summarizeReviews(analysis.requirements, requirementReviews),
    [analysis.requirements, requirementReviews],
  )

  const activeBrief = hasManualBriefEdits && manualBrief ? manualBrief : reviewedBrief
  const confirmedCount = analysis.requirements.filter((item) => item.status === 'confirmed').length
  const unclearCount = analysis.requirements.filter((item) => item.status === 'unclear').length
  const missingCount = analysis.requirements.filter((item) => item.status === 'missing').length
  const mode = modeInfo[analysis.execution_mode] || modeInfo.demo
  const modeWarning = analysis.mode_warning
  const requirementTitles = new Map(analysis.requirements.map((item) => [item.id, item.title]))

  function handleReviewChange(id, nextReview) {
    setRequirementReviews((current) => {
      const next = { ...current }
      if (!nextReview || (!nextReview.decision && !nextReview.title && !nextReview.description)) {
        delete next[id]
      } else {
        next[id] = nextReview
      }
      return next
    })
  }

  function handleResetAllReviews() {
    setRequirementReviews({})
  }

  function saveBrief(nextBrief, isReset = false) {
    if (isReset) {
      setManualBrief(null)
      setHasManualBriefEdits(false)
      return
    }
    setManualBrief({ ...nextBrief })
    setHasManualBriefEdits(true)
  }

  function applyReviewsIntoManualBrief() {
    setManualBrief(null)
    setHasManualBriefEdits(false)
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
      <div className="review-split">
        <div className="source-card">
          <div className="source-heading"><div><span className="step-chip source-chip">SOURCE</span><h3>Original client request</h3></div><span className="source-lock">Read-only source</span></div>
          <blockquote>{renderSourceWithHighlight(sourceRequest, highlightedQuote)}</blockquote>
          {highlightedQuote && <button type="button" className="reset-brief-link source-clear-btn" onClick={() => setHighlightedQuote('')}>Clear source highlight</button>}
        </div>
        <RequirementList
          requirements={analysis.requirements}
          reviews={requirementReviews}
          onReviewChange={handleReviewChange}
          onResetAllReviews={handleResetAllReviews}
          highlightedQuote={highlightedQuote}
          onHighlightQuote={setHighlightedQuote}
        />
      </div>
      <div className="decision-grid">
        <ClarificationQuestions questions={analysis.clarification_questions} requirements={analysis.requirements} />
        <DeliverablesChecklist items={analysis.deliverables} completed={completed} onChange={setCompleted} requirements={analysis.requirements} />
      </div>
      <ProjectBrief
        brief={activeBrief}
        originalBrief={reviewedBrief}
        domain={domainNames[analysis.domain] || analysis.domain}
        executionMode={analysis.execution_mode}
        requirements={analysis.requirements}
        requirementTitles={requirementTitles}
        reviewSummary={reviewSummary}
        hasManualBriefEdits={hasManualBriefEdits}
        onSyncReviewsToBrief={applyReviewsIntoManualBrief}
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

import { forwardRef, useEffect, useMemo, useState } from 'react'
import Badge from '../common/Badge.jsx'
import Button from '../common/Button.jsx'
import RequirementList from '../requirements/RequirementList.jsx'
import ClarificationQuestions from '../questions/ClarificationQuestions.jsx'
import DeliverablesChecklist from '../checklist/DeliverablesChecklist.jsx'
import ProjectBrief from '../brief/ProjectBrief.jsx'
import { applyReviewsToBrief, mergeBriefFields, summarizeReviews } from '../../utils/requirementReview.js'
import { BRIEF_FIELDS } from '../../utils/formatBrief.js'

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

function normalizeHighlightRanges(sourceText, target) {
  if (!sourceText || !target) return []
  const ranges = Array.isArray(target.spans)
    ? target.spans
        .filter((span) => Number.isInteger(span?.start) && Number.isInteger(span?.end) && span.start >= 0 && span.end > span.start && span.end <= sourceText.length)
        .map((span) => ({ start: span.start, end: span.end }))
    : []
  if (!ranges.length && target.quote) {
    const index = sourceText.indexOf(target.quote)
    if (index >= 0) ranges.push({ start: index, end: index + target.quote.length })
  }
  ranges.sort((a, b) => a.start - b.start || a.end - b.end)
  const merged = []
  for (const range of ranges) {
    const prev = merged[merged.length - 1]
    if (prev && range.start <= prev.end) {
      prev.end = Math.max(prev.end, range.end)
    } else {
      merged.push({ ...range })
    }
  }
  return merged
}

function renderSourceWithHighlight(sourceText, target) {
  const ranges = normalizeHighlightRanges(sourceText, target)
  if (!ranges.length) return sourceText
  const parts = []
  let cursor = 0
  for (const range of ranges) {
    if (range.start > cursor) {
      parts.push(sourceText.slice(cursor, range.start))
    }
    parts.push(<mark className="source-highlight" key={`${range.start}-${range.end}`}>{sourceText.slice(range.start, range.end)}</mark>)
    cursor = range.end
  }
  if (cursor < sourceText.length) {
    parts.push(sourceText.slice(cursor))
  }
  return parts
}

function describeFallbackStage(analysis) {
  const warning = analysis?.mode_warning || ''
  if (/scope generation/i.test(warning)) {
    return 'Fallback stage: Scope generation used deterministic templates while verified requirements were preserved.'
  }
  if (/semantic verif/i.test(warning)) {
    return 'Fallback stage: Evidence verification used deterministic quote checks.'
  }
  if (analysis?.execution_mode === 'fallback') {
    return 'Fallback stage: Extraction, evidence checks, and scope generation ran in deterministic local mode.'
  }
  return ''
}

const AnalysisWorkspace = forwardRef(function AnalysisWorkspace({
  analysis,
  sourceRequest,
  initialDraftState = null,
  onDraftStateChange,
  onStartNew,
  isPreviewSession = false,
  onExitPreview,
  hasRealDraftBehindPreview = false,
  onClearSavedDraft,
  onRetryAnalysis,
  isRetrying = false,
  retryError = '',
  onBriefDirtyChange,
}, ref) {
  const [completed, setCompleted] = useState(() => new Set(initialDraftState?.completedIds || []))
  const [requirementReviews, setRequirementReviews] = useState(() => initialDraftState?.requirementReviews || {})
  const [highlightedTarget, setHighlightedTarget] = useState(null)
  const [manualBrief, setManualBrief] = useState(() => initialDraftState?.manualBrief || null)
  const [manualEditedFields, setManualEditedFields] = useState(() => {
    if (Array.isArray(initialDraftState?.manualEditedFields) && initialDraftState.manualEditedFields.length) {
      return initialDraftState.manualEditedFields
    }
    if (initialDraftState?.hasManualBriefEdits && initialDraftState?.manualBrief) {
      return BRIEF_FIELDS
        .map(({ key }) => key)
        .filter((key) => initialDraftState.manualBrief[key] !== analysis.project_brief?.[key])
    }
    return []
  })
  const hasManualBriefEdits = manualEditedFields.length > 0

  useEffect(() => {
    onDraftStateChange?.({
      requirementReviews,
      completedIds: Array.from(completed),
      manualBrief,
      manualEditedFields,
      hasManualBriefEdits,
    })
  }, [requirementReviews, completed, manualBrief, manualEditedFields, hasManualBriefEdits, onDraftStateChange])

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

  const activeBrief = useMemo(
    () => mergeBriefFields(reviewedBrief, manualBrief, manualEditedFields),
    [reviewedBrief, manualBrief, manualEditedFields],
  )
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
      setManualEditedFields([])
      return
    }
    const nextLocked = BRIEF_FIELDS
      .map(({ key }) => key)
      .filter((key) => nextBrief[key] !== reviewedBrief[key])
    setManualBrief({ ...nextBrief })
    setManualEditedFields(nextLocked)
  }

  function applyReviewsIntoManualBrief() {
    // Only unlock fields whose manual values collide with review-synchronized updates; preserve timeline/budget edits.
    const reviewManagedKeys = new Set([
      'project_overview',
      'objectives',
      'functional_requirements',
      'non_functional_requirements',
      'user_roles_responsibilities',
      'technical_considerations',
      'deliverables',
      'assumptions',
      'open_questions',
    ])
    setManualEditedFields((prev) => prev.filter((key) => !reviewManagedKeys.has(key)))
  }

  return (
    <section className="analysis-section page-width" id="analysis-results" ref={ref} aria-labelledby="analysis-title">
      <div className="analysis-title-row">
        <div><p className="eyebrow">REVIEW WORKSPACE</p><h2 id="analysis-title">Your brief, before the build.</h2><p className="analysis-subtitle">Review each statement against the original request before treating it as project scope.</p></div>
        <div className="analysis-actions">
          <Badge tone={mode.tone}>{mode.label}</Badge>
          {isPreviewSession && onExitPreview && (
            <Button variant="quiet" onClick={onExitPreview}>
              {hasRealDraftBehindPreview ? 'Back to saved draft' : 'Exit demo preview'}
            </Button>
          )}
          <Button variant="quiet" onClick={onStartNew}>Start new analysis <span aria-hidden="true">↗</span></Button>
        </div>
      </div>
      <div className={`execution-notice execution-${mode.tone}`} role="status">
        <div>
          <strong>{mode.message}</strong>
          {analysis.summary && <p>{analysis.summary}</p>}
          {modeWarning && <p className="mode-warning">{modeWarning}</p>}
          {describeFallbackStage(analysis) && <p className="stage-fallback-note">{describeFallbackStage(analysis)}</p>}
          <p className="local-storage-note">
            {isPreviewSession
              ? 'Preview demo stays temporary in memory and does not overwrite your saved browser draft.'
              : `Your reviews, checklist ticks, and brief edits are saved locally in this browser only. No API keys are stored.${onClearSavedDraft ? ' Use Clear saved draft anytime for a fresh start.' : ''}`}
          </p>
        </div>
        <div className="execution-meta-actions">
          <span className="verification-mode">Verification: {analysis.verification_mode}</span>
          {!isPreviewSession && onRetryAnalysis && (analysis.execution_mode === 'fallback' || analysis.demo_mode || Boolean(modeWarning)) && (
            <Button type="button" variant="quiet" onClick={onRetryAnalysis} disabled={isRetrying}>
              {isRetrying ? 'Retrying…' : 'Retry AI analysis'}
            </Button>
          )}
        </div>
      </div>
      {retryError && (
        <div className="validation-message validation-with-retry" role="alert">
          <span>Retry failed while preserving your existing results: {retryError}</span>
          {onRetryAnalysis && (
            <button type="button" className="retry-inline-btn" onClick={onRetryAnalysis} disabled={isRetrying}>
              Retry analysis
            </button>
          )}
        </div>
      )}
      <div className="overview-grid" aria-label="Requirement overview">
        <OverviewCard label="Requirements reviewed" value={analysis.requirements.length} note={domainNames[analysis.domain] || analysis.domain} tone="neutral" />
        <OverviewCard label="Confirmed" value={confirmedCount} note="Supported scope" tone="confirmed" />
        <OverviewCard label="Unclear" value={unclearCount} note="Needs a more specific answer" tone="unclear" />
        <OverviewCard label="Missing" value={missingCount} note="Not specified in the request" tone="missing" />
      </div>
      <div className="review-split">
        <section className="source-card" tabIndex={0} aria-labelledby="source-card-title">
          <div className="source-heading"><div><span className="step-chip source-chip">SOURCE</span><h3 id="source-card-title">Original client request</h3></div><span className="source-lock">Read-only source</span></div>
          <blockquote>{renderSourceWithHighlight(sourceRequest, highlightedTarget)}</blockquote>
          {highlightedTarget && <button type="button" className="reset-brief-link source-clear-btn" onClick={() => setHighlightedTarget(null)}>Clear source highlight</button>}
        </section>
        <RequirementList
          requirements={analysis.requirements}
          reviews={requirementReviews}
          onReviewChange={handleReviewChange}
          onResetAllReviews={handleResetAllReviews}
          highlightedTarget={highlightedTarget}
          onHighlightTarget={setHighlightedTarget}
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
        clarificationQuestions={analysis.clarification_questions}
        deliverables={analysis.deliverables}
        completedIds={Array.from(completed)}
        requirementReviews={requirementReviews}
        requirementTitles={requirementTitles}
        reviewSummary={reviewSummary}
        hasManualBriefEdits={hasManualBriefEdits}
        onSyncReviewsToBrief={applyReviewsIntoManualBrief}
        onSaveBrief={saveBrief}
        onStartNew={onStartNew}
        onClearSavedDraft={onClearSavedDraft}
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

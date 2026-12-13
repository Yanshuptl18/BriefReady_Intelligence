import { forwardRef, useEffect, useMemo, useState } from 'react'
import Badge from '../common/Badge.jsx'
import Button from '../common/Button.jsx'
import NoticeBanner from '../common/NoticeBanner.jsx'
import SectionHeader from '../common/SectionHeader.jsx'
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
  const validDeliverableIds = useMemo(
    () => new Set((analysis.deliverables || []).map((item) => item.id)),
    [analysis.deliverables],
  )
  const validRequirementIds = useMemo(
    () => new Set((analysis.requirements || []).map((item) => item.id)),
    [analysis.requirements],
  )
  const [completed, setCompleted] = useState(
    () => new Set((initialDraftState?.completedIds || []).filter((id) => validDeliverableIds.has(id))),
  )
  const [requirementReviews, setRequirementReviews] = useState(() => {
    const raw = initialDraftState?.requirementReviews || {}
    return Object.fromEntries(Object.entries(raw).filter(([id]) => validRequirementIds.has(id)))
  })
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
  const contradictedCount = analysis.requirements.filter((item) => item.verification_outcome === 'contradicted').length
  const flaggedCount = analysis.requirements.filter((item) => item.needs_human_review || item.verification_outcome === 'contradicted').length
  const blockingQuestionsCount = analysis.clarification_questions.filter((item) => item.priority === 'blocking').length
  const deliverablesDoneCount = analysis.deliverables.filter((item) => completed.has(item.id)).length
  const activeHighlightRanges = useMemo(
    () => normalizeHighlightRanges(sourceRequest, highlightedTarget),
    [sourceRequest, highlightedTarget],
  )
  const mode = modeInfo[analysis.execution_mode] || modeInfo.demo
  const modeWarning = analysis.mode_warning
  const fallbackStageNote = describeFallbackStage(analysis)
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
      <SectionHeader
        eyebrow={isPreviewSession ? 'INTERACTIVE SAMPLE' : 'REVIEW WORKSPACE'}
        title="Your brief, before the build."
        titleId="analysis-title"
        subtitle={isPreviewSession
          ? 'Explore how BriefReady links client wording to verified requirements, open questions, and deliverables.'
          : 'Verify extracted requirements against the original client message before committing scope.'}
        className="analysis-title-row"
        actions={(
          <div className="analysis-actions">
            <Badge tone={mode.tone}>{mode.label}</Badge>
            <Button variant="quiet" size="sm" onClick={onStartNew}>
              Start new analysis <span aria-hidden="true">↗</span>
            </Button>
          </div>
        )}
      />

      {isPreviewSession && (
        <NoticeBanner
          tone="demo"
          role="status"
          title="Preview Demo Mode — Sample AI Document Analysis Workspace"
          className="preview-demo-banner"
          actions={onExitPreview ? (
            <Button variant="primary" size="sm" onClick={onExitPreview}>
              {hasRealDraftBehindPreview ? 'Back to saved draft' : 'Exit demo preview'}
            </Button>
          ) : null}
        >
          {hasRealDraftBehindPreview
            ? 'Showing pre-authored sample data. Your saved real browser draft is safely paused and will not be overwritten.'
            : 'Showing pre-authored sample data (not an analysis of your own text). Any reviews or brief edits here stay in memory only.'}
        </NoticeBanner>
      )}

      <NoticeBanner
        tone={mode.tone}
        role="status"
        className={`execution-notice execution-${mode.tone}`}
        title={mode.message}
        actions={(
          <div className="execution-meta-actions">
            <span className="verification-mode">Verification: {analysis.verification_mode}</span>
            {!isPreviewSession && onRetryAnalysis && (analysis.execution_mode === 'fallback' || analysis.demo_mode || Boolean(modeWarning)) && (
              <Button type="button" variant="quiet" size="sm" onClick={onRetryAnalysis} disabled={isRetrying}>
                {isRetrying ? 'Retrying…' : 'Retry AI analysis'}
              </Button>
            )}
          </div>
        )}
      >
        {(analysis.summary || modeWarning || fallbackStageNote) && (
          <div className="execution-details">
            {analysis.summary && <p>{analysis.summary}</p>}
            {modeWarning && <p className="mode-warning">{modeWarning}</p>}
            {fallbackStageNote && <p className="stage-fallback-note">{fallbackStageNote}</p>}
          </div>
        )}
        <p className="local-storage-note">
          {isPreviewSession
            ? 'Preview demo stays in memory only and will not overwrite your saved browser draft.'
            : `Reviews, checklist ticks, and brief edits save locally in this browser.${onClearSavedDraft ? ' Use Clear saved draft anytime to reset.' : ''}`}
        </p>
      </NoticeBanner>

      {retryError && (
        <NoticeBanner
          tone="error"
          role="alert"
          className="workspace-retry-banner"
          actions={onRetryAnalysis ? (
            <Button type="button" variant="danger" size="sm" onClick={onRetryAnalysis} disabled={isRetrying}>
              Retry analysis
            </Button>
          ) : null}
        >
          Retry failed while preserving your existing results: {retryError}
        </NoticeBanner>
      )}

      <div className="overview-grid" aria-label="Requirement and scope overview">
        <OverviewCard
          label="Requirements"
          value={analysis.requirements.length}
          note={`${reviewSummary.reviewedCount} reviewed · ${domainNames[analysis.domain] || analysis.domain}`}
          tone="neutral"
        />
        <OverviewCard
          label="Confirmed"
          value={confirmedCount}
          note="Supported by source text"
          tone="confirmed"
        />
        <OverviewCard
          label="Unclear"
          value={unclearCount}
          note="Needs a specific answer"
          tone="unclear"
        />
        <OverviewCard
          label="Missing"
          value={missingCount}
          note="Not stated in request"
          tone="missing"
        />
        <OverviewCard
          label="Flagged & conflicts"
          value={flaggedCount}
          note={contradictedCount ? `${contradictedCount} contradicted in source` : 'No source conflicts flagged'}
          tone={contradictedCount ? 'danger' : 'review'}
        />
        <OverviewCard
          label="Open questions & deliverables"
          value={analysis.clarification_questions.length}
          note={`${blockingQuestionsCount} blocking · ${deliverablesDoneCount}/${analysis.deliverables.length} deliverables done`}
          tone="neutral"
        />
      </div>

      <div className="review-split">
        <section className="source-card" tabIndex={0} aria-labelledby="source-card-title">
          <div className="source-heading">
            <div>
              <span className="step-chip source-chip" aria-hidden="true">SOURCE</span>
              <h3 id="source-card-title">Original client request</h3>
            </div>
            <span className="source-lock">
              {activeHighlightRanges.length
                ? `${activeHighlightRanges.length} span${activeHighlightRanges.length > 1 ? 's' : ''} highlighted`
                : 'Read-only source'}
            </span>
          </div>
          {highlightedTarget ? (
            <div className="source-highlight-toolbar">
              <span className="source-highlight-status">
                {activeHighlightRanges.length
                  ? 'Matching source excerpt highlighted below'
                  : 'Referenced quote could not be matched inside source'}
              </span>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                className="source-clear-btn"
                onClick={() => setHighlightedTarget(null)}
              >
                Clear source highlight
              </Button>
            </div>
          ) : (
            <p className="source-hint">Choose &ldquo;Show in source&rdquo; on any requirement card to highlight supporting wording.</p>
          )}
          <blockquote>{renderSourceWithHighlight(sourceRequest, highlightedTarget)}</blockquote>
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
        verificationMode={analysis.verification_mode}
        analysisSummary={analysis.summary}
        isPreviewSession={isPreviewSession}
        requirements={analysis.requirements}
        clarificationQuestions={analysis.clarification_questions}
        deliverables={analysis.deliverables}
        completedIds={Array.from(completed)}
        requirementReviews={requirementReviews}
        requirementTitles={requirementTitles}
        reviewSummary={reviewSummary}
        hasManualBriefEdits={hasManualBriefEdits}
        manualEditedFields={manualEditedFields}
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
  const icon = {
    confirmed: '✓',
    unclear: '…',
    missing: '—',
    danger: '!',
    review: '⚑',
    neutral: '◌',
  }[tone] || '◌'
  return (
    <article className={`overview-card overview-${tone}`}>
      <div className="overview-top">
        <span>{label}</span>
        <span className="overview-icon" aria-hidden="true">{icon}</span>
      </div>
      <strong>{value}</strong>
      <small>{note}</small>
    </article>
  )
}

export default AnalysisWorkspace

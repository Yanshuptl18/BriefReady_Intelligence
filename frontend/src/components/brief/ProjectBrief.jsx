import { useEffect, useMemo, useState } from 'react'
import {
  BRIEF_FIELDS,
  buildExportFilename,
  downloadTextFile,
  executionModeLabel,
  formatBrief,
  formatBriefJson,
  formatBriefMarkdown,
} from '../../utils/formatBrief.js'
import { exportBriefPdf } from '../../utils/exportBriefPdf.js'
import { formatReviewSummaryLine } from '../../utils/requirementReview.js'
import Button from '../common/Button.jsx'

function sameBrief(left, right) {
  return BRIEF_FIELDS.every(({ key }) => String(left?.[key] ?? '') === String(right?.[key] ?? ''))
}

export default function ProjectBrief({
  brief,
  originalBrief,
  domain,
  executionMode,
  requirements = [],
  clarificationQuestions = [],
  deliverables = [],
  completedIds = [],
  requirementReviews = {},
  reviewSummary = null,
  hasManualBriefEdits = false,
  onSyncReviewsToBrief,
  onSaveBrief,
  onStartNew,
  onClearSavedDraft,
  onDirtyChange,
}) {
  const [savedBrief, setSavedBrief] = useState(brief)
  const [draft, setDraft] = useState(brief)
  const [editing, setEditing] = useState(false)
  const [copyFeedback, setCopyFeedback] = useState('')
  const [manualCopyText, setManualCopyText] = useState('')
  const [validationError, setValidationError] = useState('')
  const current = editing ? draft : savedBrief
  const hasLocalChanges = useMemo(
    () => !sameBrief(savedBrief, originalBrief) || (editing && !sameBrief(draft, savedBrief)),
    [savedBrief, originalBrief, editing, draft],
  )
  const reviewSummaryLine = formatReviewSummaryLine(reviewSummary)

  useEffect(() => {
    setSavedBrief(brief)
    setDraft(brief)
    setEditing(false)
    setValidationError('')
  }, [brief])

  useEffect(() => {
    onDirtyChange?.(hasLocalChanges)
  }, [hasLocalChanges, onDirtyChange])

  function saveChanges(event) {
    event.preventDefault()
    const emptyField = BRIEF_FIELDS.find(({ key }) => !draft[key]?.trim())
    const tooLong = BRIEF_FIELDS.find(({ key }) => (draft[key] || '').length > 5_000)
    if (emptyField) {
      setValidationError(`${emptyField.label} cannot be empty. Use “To be confirmed” when the detail is unknown.`)
      return
    }
    if (tooLong) {
      setValidationError(`${tooLong.label} must be 5,000 characters or fewer.`)
      return
    }
    const next = Object.fromEntries(BRIEF_FIELDS.map(({ key }) => [key, draft[key].trim()]))
    setSavedBrief(next)
    setDraft(next)
    onSaveBrief(next, false)
    setEditing(false)
    setValidationError('')
    setCopyFeedback('Your edits are saved in this page. They are not sent to the backend.')
  }

  function cancelChanges() {
    setDraft({ ...savedBrief })
    setEditing(false)
    setValidationError('')
  }

  function resetBrief() {
    if (hasLocalChanges && !window.confirm('Discard your local brief edits and restore the generated version?')) return
    const generated = { ...originalBrief }
    setSavedBrief(generated)
    setDraft(generated)
    onSaveBrief(generated, true)
    setEditing(false)
    setValidationError('')
    setCopyFeedback('Brief restored to the generated backend version.')
  }

  async function copyBrief() {
    const text = formatBrief(current, { domain, executionMode, reviewSummary })
    try {
      if (!navigator.clipboard?.writeText) throw new Error('clipboard unavailable')
      await navigator.clipboard.writeText(text)
      setManualCopyText('')
      setCopyFeedback('Current brief copied to the clipboard.')
    } catch {
      setManualCopyText(text)
      setCopyFeedback('Clipboard access was blocked. Select and copy the text below.')
    }
  }

  async function downloadPdf() {
    try {
      const filename = await exportBriefPdf(current, { domain, executionMode, reviewSummary })
      setCopyFeedback(`PDF downloaded: ${filename}`)
    } catch {
      setCopyFeedback('The PDF could not be generated in this browser. You can still copy the brief text.')
    }
  }

  function downloadMarkdown() {
    try {
      const content = formatBriefMarkdown(current, {
        domain,
        executionMode,
        reviewSummary,
        requirements,
        clarificationQuestions,
        deliverables,
        completedIds,
        requirementReviews,
      })
      const filename = downloadTextFile(content, buildExportFilename('md'), 'text/markdown;charset=utf-8')
      setCopyFeedback(`Markdown exported: ${filename}`)
    } catch {
      setCopyFeedback('Markdown export failed in this browser.')
    }
  }

  function downloadJson() {
    try {
      const content = formatBriefJson(current, {
        domain,
        executionMode,
        reviewSummary,
        requirements,
        clarificationQuestions,
        deliverables,
        completedIds,
        requirementReviews,
      })
      const filename = downloadTextFile(content, buildExportFilename('json'), 'application/json;charset=utf-8')
      setCopyFeedback(`JSON exported: ${filename}`)
    } catch {
      setCopyFeedback('JSON export failed in this browser.')
    }
  }

  return (
    <section className="brief-panel" aria-labelledby="brief-title">
      <div className="brief-heading">
        <div>
          <p className="eyebrow">HUMAN-REVIEWED DRAFT</p>
          <h3 id="brief-title">Project Brief</h3>
          <p>Edit this copy in your browser. Backend results stay unchanged.{reviewSummaryLine ? ` ${reviewSummaryLine}.` : ''}</p>
        </div>
        <span className="brief-draft-tag">{executionModeLabel(executionMode)} · DRAFT</span>
      </div>
      {hasManualBriefEdits && reviewSummary?.reviewedCount > 0 && onSyncReviewsToBrief && (
        <div className="brief-sync-note">
          <span>Requirement review updates are available while keeping your manual brief edits safe.</span>
          <button type="button" className="reset-brief-link" onClick={onSyncReviewsToBrief}>Apply requirement reviews to brief</button>
        </div>
      )}
      {editing ? (
        <form className="brief-editor" onSubmit={saveChanges}>
          <div className="editor-grid">
            {BRIEF_FIELDS.map(({ key, label }) => (
              <label className={`editor-field editor-${key}`} key={key} htmlFor={`brief-editor-${key}`}>
                <span>{label}</span>
                <textarea
                  id={`brief-editor-${key}`}
                  name={key}
                  value={draft[key] ?? ''}
                  maxLength={5000}
                  onChange={(event) => {
                    setDraft((currentDraft) => ({ ...currentDraft, [key]: event.target.value }))
                    setValidationError('')
                  }}
                  rows={key === 'project_overview' || key === 'budget' || key === 'timeline' ? 2 : 4}
                />
              </label>
            ))}
          </div>
          {validationError && <p className="validation-message" role="alert">{validationError}</p>}
          <div className="editor-actions">
            <Button type="button" variant="quiet" onClick={cancelChanges}>Cancel edits</Button>
            <Button type="submit">Save changes <span aria-hidden="true">✓</span></Button>
          </div>
        </form>
      ) : (
        <div className="brief-content">
          {BRIEF_FIELDS.map(({ key, label }) => {
            const value = savedBrief[key] || 'To be confirmed.'
            const isTbc = value.trim() === 'To be confirmed.'
            return (
              <article className={`brief-field brief-field-${key}`} key={key}>
                <h4>{label}</h4>
                <p className={isTbc ? 'brief-value-tbc' : ''}>{value}</p>
              </article>
            )
          })}
        </div>
      )}
      <div className="brief-actions">
        <div className="brief-actions-left">
          {editing ? (
            <Button type="button" variant="quiet" onClick={resetBrief}>Reset to generated</Button>
          ) : (
            <>
              <Button
                type="button"
                variant="quiet"
                onClick={() => {
                  setDraft({ ...savedBrief })
                  setEditing(true)
                  setCopyFeedback('')
                  setManualCopyText('')
                }}
              >
                Edit brief <span aria-hidden="true">✎</span>
              </Button>
              <Button type="button" variant="quiet" onClick={resetBrief} disabled={!hasLocalChanges}>Reset to generated</Button>
            </>
          )}
        </div>
        <div className="brief-actions-right">
          {onClearSavedDraft && <Button type="button" variant="quiet" onClick={onClearSavedDraft}>Clear saved draft</Button>}
          <Button type="button" variant="quiet" onClick={onStartNew}>Start new analysis</Button>
          <Button type="button" variant="quiet" onClick={copyBrief}>Copy brief <span aria-hidden="true">⧉</span></Button>
          <Button type="button" variant="quiet" onClick={downloadMarkdown}>Export Markdown</Button>
          <Button type="button" variant="quiet" onClick={downloadJson}>Export JSON</Button>
          <Button type="button" onClick={downloadPdf}>Download PDF <span aria-hidden="true">↓</span></Button>
        </div>
      </div>
      <p className="copy-feedback" role="status" aria-live="polite">{copyFeedback}</p>
      {manualCopyText && (
        <label className="manual-copy" htmlFor="manual-copy-brief">
          <span>Brief text for manual copying</span>
          <textarea id="manual-copy-brief" name="manual_copy_brief" readOnly value={manualCopyText} onFocus={(event) => event.target.select()} />
        </label>
      )}
    </section>
  )
}

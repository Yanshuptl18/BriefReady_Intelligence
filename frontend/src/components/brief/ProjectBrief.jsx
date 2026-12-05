import { useEffect, useMemo, useState } from 'react'
import { BRIEF_FIELDS, executionModeLabel, formatBrief } from '../../utils/formatBrief.js'
import { exportBriefPdf } from '../../utils/exportBriefPdf.js'
import Button from '../common/Button.jsx'

function sameBrief(left, right) {
  return BRIEF_FIELDS.every(({ key }) => String(left?.[key] ?? 'To be confirmed.') === String(right?.[key] ?? 'To be confirmed.'))
}

function completeBrief(brief) {
  return Object.fromEntries(BRIEF_FIELDS.map(({ key }) => [key, String(brief?.[key] ?? 'To be confirmed.')]))
}

export default function ProjectBrief({
  brief, originalBrief, domain, executionMode, onSaveBrief, onStartNew, onDirtyChange,
}) {
  const [savedBrief, setSavedBrief] = useState(() => completeBrief(brief))
  const [draft, setDraft] = useState(() => completeBrief(brief))
  const [editing, setEditing] = useState(false)
  const [copyFeedback, setCopyFeedback] = useState('')
  const [manualCopyText, setManualCopyText] = useState('')
  const [validationError, setValidationError] = useState('')
  const current = editing ? draft : savedBrief
  const hasLocalChanges = useMemo(
    () => !sameBrief(savedBrief, originalBrief) || (editing && !sameBrief(draft, savedBrief)),
    [savedBrief, originalBrief, editing, draft],
  )

  useEffect(() => {
    const completed = completeBrief(brief)
    setSavedBrief(completed)
    setDraft(completed)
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
    onSaveBrief(next)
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
    const generated = completeBrief(originalBrief)
    setSavedBrief(generated)
    setDraft(generated)
    onSaveBrief(generated)
    setEditing(false)
    setValidationError('')
    setCopyFeedback('Brief restored to the generated backend version.')
  }

  async function copyBrief() {
    const text = formatBrief(current, { domain, executionMode })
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
      const filename = await exportBriefPdf(savedBrief, { domain, executionMode })
      setCopyFeedback(`PDF downloaded: ${filename}`)
    } catch {
      setCopyFeedback('The PDF could not be generated in this browser. You can still copy the brief text.')
    }
  }

  return (
    <section className="brief-panel" aria-labelledby="brief-title">
      <div className="brief-heading">
        <div><p className="eyebrow">HUMAN-REVIEWED DRAFT</p><h3 id="brief-title">Project Brief</h3><p>Human-reviewed draft — ready for refinement. Edit this copy in your browser; the analysis response stays unchanged.</p></div>
        <span className="brief-draft-tag">{executionModeLabel(executionMode)} · DRAFT</span>
      </div>
      {editing ? (
        <form className="brief-editor" onSubmit={saveChanges}>
          <div className="editor-grid">{BRIEF_FIELDS.map(({ key, label }) => { const fieldId = `brief-editor-${key}`; return <div className={`editor-field editor-${key}`} key={key}><label htmlFor={fieldId}><span>{label}</span></label><textarea id={fieldId} name={key} value={draft[key] ?? ''} maxLength={5000} onChange={(event) => { setDraft((currentDraft) => ({ ...currentDraft, [key]: event.target.value })); setValidationError('') }} rows={key === 'project_overview' || key === 'budget' || key === 'timeline' ? 2 : 4} /></div> })}</div>
          {validationError && <p className="validation-message" role="alert">{validationError}</p>}
          <div className="editor-actions"><Button type="button" variant="quiet" onClick={cancelChanges}>Cancel edits</Button><Button type="submit">Save changes <span aria-hidden="true">✓</span></Button></div>
        </form>
      ) : (
        <div className="brief-content">{BRIEF_FIELDS.map(({ key, label }) => <article className="brief-field" key={key}><h4>{label}</h4><p>{savedBrief[key] || 'To be confirmed.'}</p></article>)}</div>
      )}
      <div className="brief-actions">
        <div className="brief-actions-left">
          {editing ? <Button type="button" variant="quiet" onClick={resetBrief}>Reset to generated</Button> : <><Button type="button" variant="quiet" onClick={() => { setDraft({ ...savedBrief }); setEditing(true); setCopyFeedback(''); setManualCopyText('') }}>Edit brief <span aria-hidden="true">✎</span></Button><Button type="button" variant="quiet" onClick={resetBrief} disabled={!hasLocalChanges}>Reset to generated</Button></>}
        </div>
        <div className="brief-actions-right"><Button type="button" variant="quiet" onClick={onStartNew}>Start new analysis</Button><Button type="button" variant="quiet" onClick={copyBrief}>Copy brief <span aria-hidden="true">⧉</span></Button><Button type="button" onClick={downloadPdf}>Download PDF <span aria-hidden="true">↓</span></Button></div>
      </div>
      <p className="copy-feedback" role="status" aria-live="polite">{copyFeedback}</p>
      {manualCopyText && <div className="manual-copy"><label htmlFor="brief-manual-copy"><span>Brief text for manual copying</span></label><textarea id="brief-manual-copy" name="brief_manual_copy" readOnly value={manualCopyText} onFocus={(event) => event.target.select()} /></div>}
    </section>
  )
}

import { useEffect, useState } from 'react'
import { BRIEF_FIELDS } from '../../data/demoData.js'
import { formatBrief } from '../../utils/formatBrief.js'
import Button from '../common/Button.jsx'

export default function ProjectBrief({ brief, onStartNew }) {
  const [savedBrief, setSavedBrief] = useState(brief)
  const [draft, setDraft] = useState(brief)
  const [editing, setEditing] = useState(false)
  const [copyFeedback, setCopyFeedback] = useState('')

  useEffect(() => {
    setSavedBrief(brief)
    setDraft(brief)
    setEditing(false)
    setCopyFeedback('')
  }, [brief])

  function saveChanges(event) {
    event.preventDefault()
    setSavedBrief({ ...draft })
    setEditing(false)
  }

  function cancelChanges() {
    setDraft({ ...savedBrief })
    setEditing(false)
  }

  function resetBrief() {
    setSavedBrief({ ...brief })
    setDraft({ ...brief })
    setEditing(false)
    setCopyFeedback('Brief reset to its original sample preview.')
  }

  async function copyBrief() {
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard access is unavailable in this browser.')
      await navigator.clipboard.writeText(formatBrief(savedBrief))
      setCopyFeedback('Brief copied to clipboard.')
    } catch {
      setCopyFeedback('Could not access the clipboard. Check browser permissions and try again.')
    }
  }

  return (
    <section className="brief-panel" aria-labelledby="brief-title">
      <div className="brief-heading"><div><p className="eyebrow">HUMAN-REVIEWED DRAFT</p><h3 id="brief-title">Project brief</h3><p>Editable sample content. Missing details stay marked “To be confirmed”.</p></div><span className="brief-draft-tag">DRAFT · DEMO</span></div>
      {editing ? (
        <form className="brief-editor" onSubmit={saveChanges}>
          <div className="editor-grid">{BRIEF_FIELDS.map(({ key, label }) => <label className={`editor-field editor-${key}`} key={key}><span>{label}</span><textarea value={draft[key] ?? ''} onChange={(event) => setDraft((current) => ({ ...current, [key]: event.target.value }))} rows={key === 'projectOverview' || key === 'budget' ? 2 : 3} /></label>)}</div>
          <div className="editor-actions"><Button type="button" variant="quiet" onClick={cancelChanges}>Cancel</Button><Button type="submit">Save changes <span aria-hidden="true">✓</span></Button></div>
        </form>
      ) : (
        <div className="brief-content">{BRIEF_FIELDS.map(({ key, label }) => <article className="brief-field" key={key}><h4>{label}</h4><p>{savedBrief[key] || 'To be confirmed.'}</p></article>)}</div>
      )}
      <div className="brief-actions">
        {editing ? <Button variant="quiet" onClick={resetBrief}>Reset to original</Button> : <Button variant="quiet" onClick={() => { setDraft({ ...savedBrief }); setEditing(true); setCopyFeedback('') }}>Edit brief <span aria-hidden="true">✎</span></Button>}
        <div className="brief-actions-right"><Button variant="quiet" onClick={onStartNew}>Start new analysis</Button><Button onClick={copyBrief}>Copy brief <span aria-hidden="true">⧉</span></Button></div>
      </div>
      <p className={`copy-feedback ${copyFeedback.includes('Could not') ? 'copy-error' : ''}`} role="status" aria-live="polite">{copyFeedback}</p>
      {!editing && <button className="reset-brief-link" type="button" onClick={resetBrief}>Reset edits to original preview</button>}
    </section>
  )
}

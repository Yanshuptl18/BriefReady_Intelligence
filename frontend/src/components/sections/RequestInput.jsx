import Button from '../common/Button.jsx'
import { SAMPLE_REQUEST } from '../../data/demoData.js'

const domains = [
  ['web_development', 'Web Development'],
  ['mobile_applications', 'Mobile Applications'],
  ['ai_data_science', 'AI/Data Science'],
]

export default function RequestInput({
  request,
  onRequestChange,
  domain,
  onDomainChange,
  isAnalyzing,
  error,
  onAnalyze,
  onClear,
  onLoadExample,
  onPreviewDemo,
  hasSavedDraft = false,
  onClearSavedDraft,
  draftNotice = '',
  onDismissDraftNotice,
}) {
  return (
    <section className="workspace-section page-width" id="workspace" aria-labelledby="workspace-title">
      <div className="workspace-heading">
        <div><p className="eyebrow">YOUR NEXT PROJECT</p><h2 id="workspace-title">Start with the client’s words.</h2><p>Keep the original message intact. The backend returns evidence-linked analysis; Gemini is optional.</p></div>
        <span className="draft-indicator"><span /> {hasSavedDraft ? 'LOCAL DRAFT SAVED' : 'NEW DRAFT'}</span>
      </div>
      {draftNotice && (
        <div className="draft-notice-banner" role="status">
          <span>{draftNotice}</span>
          {onDismissDraftNotice && <button type="button" className="reset-brief-link" onClick={onDismissDraftNotice}>Dismiss</button>}
        </div>
      )}
      <form className="request-card" onSubmit={(event) => { event.preventDefault(); onAnalyze() }} noValidate>
        <div className="request-card-head"><div><span className="step-chip">01</span><span className="field-title">Project request</span></div><div className="request-sample-actions"><button className="sample-link" type="button" onClick={onLoadExample} disabled={isAnalyzing}>Load example request <span aria-hidden="true">↗</span></button>{onPreviewDemo && <button className="sample-link sample-link-muted" type="button" onClick={onPreviewDemo} disabled={isAnalyzing}>Preview demo</button>}</div></div>
        <label className="sr-only" htmlFor="request-input">Paste the original client request</label>
        <textarea id="request-input" value={request} onChange={(event) => onRequestChange(event.target.value)} maxLength={20000} disabled={isAnalyzing} placeholder="Paste the client’s message here. Keep their original wording so decisions can be reviewed in context." aria-invalid={Boolean(error)} aria-describedby={error ? 'request-error request-help' : 'request-help request-count'} />
        <div className="request-meta" id="request-help"><span>{request === SAMPLE_REQUEST ? 'Example request · submitted to the backend only when you analyze it.' : 'Drafts stay local in this browser only (no API keys stored); analysis is sent to the backend when submitted.'}</span><span id="request-count">{request.length.toLocaleString()} / 20,000</span></div>
        <div className="request-controls">
          <div className="domain-control"><label htmlFor="project-domain"><span className="step-chip step-chip-muted">02</span> Project domain</label><select id="project-domain" name="project_domain" value={domain} onChange={(event) => onDomainChange(event.target.value)} disabled={isAnalyzing}>{domains.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></div>
          <div className="request-actions">
            {hasSavedDraft && onClearSavedDraft && (
              <Button type="button" variant="quiet" onClick={onClearSavedDraft} disabled={isAnalyzing}>Clear saved draft</Button>
            )}
            <Button type="button" variant="quiet" onClick={onClear} disabled={isAnalyzing}>Clear</Button>
            <Button type="submit" disabled={isAnalyzing}>{isAnalyzing ? <><span className="button-spinner" aria-hidden="true" /> Analyzing…</> : <>Analyze request <span aria-hidden="true">↗</span></>}</Button>
          </div>
        </div>
        {error && (
          <div className="validation-message validation-with-retry" id="request-error" role="alert">
            <span><span aria-hidden="true">! </span>{error}</span>
            {request.trim() && (
              <button type="button" className="retry-inline-btn" onClick={onAnalyze} disabled={isAnalyzing}>Retry analysis</button>
            )}
          </div>
        )}
      </form>
      <div className="domain-note"><span className="domain-note-label">AVAILABLE DOMAINS</span><span>Web Development</span><i /><span>Mobile Applications</span><i /><span>AI/Data Science</span></div>
    </section>
  )
}

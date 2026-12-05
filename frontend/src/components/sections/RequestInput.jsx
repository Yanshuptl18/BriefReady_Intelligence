import Button from '../common/Button.jsx'
import { SAMPLE_REQUEST } from '../../data/demoData.js'

const domains = ['Web Development', 'Mobile Applications', 'AI/Data Science']

export default function RequestInput({ request, onRequestChange, domain, onDomainChange, isAnalyzing, error, onAnalyze, onClear, onLoadExample }) {
  return (
    <section className="workspace-section page-width" id="workspace" aria-labelledby="workspace-title">
      <div className="workspace-heading">
        <div><p className="eyebrow">YOUR NEXT PROJECT</p><h2 id="workspace-title">Start with the client’s words.</h2><p>Keep the original message intact. The demo preview below uses separate bundled sample data.</p></div>
        <span className="draft-indicator"><span /> NEW DRAFT</span>
      </div>
      <form className="request-card" onSubmit={(event) => { event.preventDefault(); onAnalyze() }} noValidate>
        <div className="request-card-head"><div><span className="step-chip">01</span><span className="field-title">Project request</span></div><button className="sample-link" type="button" onClick={onLoadExample}>Load example request <span aria-hidden="true">↗</span></button></div>
        <label className="sr-only" htmlFor="request-input">Paste the original client request</label>
        <textarea id="request-input" value={request} onChange={(event) => onRequestChange(event.target.value)} maxLength={4000} placeholder="Paste the client’s message here. Keep their original wording so decisions can be reviewed in context." aria-invalid={Boolean(error)} aria-describedby={error ? 'request-error request-help' : 'request-help request-count'} />
        <div className="request-meta" id="request-help"><span>{request === SAMPLE_REQUEST ? 'Synthetic example input · not an actual client request.' : 'Your request stays in this browser and is not analyzed in demo mode.'}</span><span id="request-count">{request.length.toLocaleString()} / 4,000</span></div>
        <div className="request-controls">
          <div className="domain-control"><label htmlFor="project-domain"><span className="step-chip step-chip-muted">02</span> Project domain</label><select id="project-domain" value={domain} onChange={(event) => onDomainChange(event.target.value)}>{domains.map((option) => <option key={option} value={option}>{option}</option>)}</select></div>
          <div className="request-actions"><Button type="button" variant="quiet" onClick={onClear} disabled={isAnalyzing}>Clear</Button><Button type="submit" disabled={isAnalyzing}>{isAnalyzing ? <><span className="button-spinner" aria-hidden="true" /> Preparing demo…</> : <>Analyze request <span aria-hidden="true">↗</span></>}</Button></div>
        </div>
        {error && <p className="validation-message" id="request-error" role="alert"><span aria-hidden="true">!</span>{error}</p>}
      </form>
      <div className="domain-note"><span className="domain-note-label">AVAILABLE DOMAINS</span><span>Web Development</span><i /><span>Mobile Applications</span><i /><span>AI/Data Science</span></div>
    </section>
  )
}

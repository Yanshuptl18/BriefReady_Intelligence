import Badge from '../common/Badge.jsx'
import Button from '../common/Button.jsx'
import NoticeBanner from '../common/NoticeBanner.jsx'
import SectionHeader from '../common/SectionHeader.jsx'
import { SAMPLE_REQUEST } from '../../data/demoData.js'

const MAX_REQUEST_CHARS = 20000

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
  const isNearLimit = request.length >= 18000

  return (
    <section className="workspace-section page-width" id="workspace" aria-labelledby="workspace-title">
      <SectionHeader
        eyebrow="YOUR NEXT PROJECT"
        title="Start with the client’s words."
        titleId="workspace-title"
        subtitle="Keep the original message intact. The backend returns evidence-linked analysis; Gemini is optional."
        className="workspace-heading"
        actions={(
          <Badge tone={hasSavedDraft ? 'confirmed' : 'neutral'} className="draft-indicator">
            <span className="draft-indicator-dot" aria-hidden="true" />
            <span>{hasSavedDraft ? 'LOCAL DRAFT SAVED' : 'NEW DRAFT'}</span>
          </Badge>
        )}
      />
      {draftNotice && (
        <NoticeBanner
          tone="info"
          role="status"
          className="workspace-draft-banner"
          actions={onDismissDraftNotice ? (
            <Button type="button" variant="quiet" size="sm" onClick={onDismissDraftNotice}>
              Dismiss
            </Button>
          ) : null}
        >
          {draftNotice}
        </NoticeBanner>
      )}
      <form className="request-card" onSubmit={(event) => { event.preventDefault(); onAnalyze() }} noValidate>
        <div className="request-card-head">
          <div className="request-step-label">
            <span className="step-chip" aria-hidden="true">01</span>
            <label className="field-title" htmlFor="request-input">Paste the original client request</label>
          </div>
          <div className="request-sample-actions">
            <Button type="button" variant="secondary" size="sm" onClick={onLoadExample} disabled={isAnalyzing}>
              Load example request <span aria-hidden="true">↗</span>
            </Button>
            {onPreviewDemo && (
              <Button type="button" variant="secondary" size="sm" onClick={onPreviewDemo} disabled={isAnalyzing}>
                Preview demo <span aria-hidden="true">→</span>
              </Button>
            )}
          </div>
        </div>
        <textarea
          id="request-input"
          name="client_request"
          value={request}
          onChange={(event) => onRequestChange(event.target.value)}
          maxLength={MAX_REQUEST_CHARS}
          disabled={isAnalyzing}
          placeholder="Paste the client’s message here—emails, meeting notes, or chat threads. Keep their wording intact so evidence spans match accurately."
          aria-invalid={Boolean(error)}
          aria-describedby={error ? 'request-error request-help request-count' : 'request-help request-count'}
        />
        <div className="request-meta" id="request-help">
          <span className="request-help-copy">
            {request === SAMPLE_REQUEST
              ? 'Example request loaded — submitted to the backend only when you analyze it.'
              : 'Drafts save locally in this browser only; submitted to the backend when you analyze.'}
          </span>
          <span
            id="request-count"
            className={`request-char-count ${isNearLimit ? 'request-char-count-near' : ''}`.trim()}
          >
            {request.length.toLocaleString()} / {MAX_REQUEST_CHARS.toLocaleString()}
          </span>
        </div>
        <div className="request-controls">
          <div className="domain-control">
            <label htmlFor="project-domain">
              <span className="step-chip step-chip-muted" aria-hidden="true">02</span>
              <span>Project domain</span>
            </label>
            <select
              id="project-domain"
              name="project_domain"
              value={domain}
              onChange={(event) => onDomainChange(event.target.value)}
              disabled={isAnalyzing}
            >
              {domains.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select>
          </div>
          <div className="request-actions-group">
            <div className="request-actions">
              <Button
                type="button"
                variant="quiet"
                onClick={onClear}
                disabled={isAnalyzing || !request}
                title="Empty the text box above without discarding any saved results or brief edits"
              >
                Clear input
              </Button>
              {hasSavedDraft && onClearSavedDraft && (
                <Button
                  type="button"
                  variant="danger"
                  onClick={onClearSavedDraft}
                  disabled={isAnalyzing}
                  title="Permanently clear your saved browser draft, analysis results, and brief edits"
                >
                  Clear saved draft
                </Button>
              )}
              <Button type="submit" disabled={isAnalyzing}>
                {isAnalyzing ? (
                  <>
                    <span className="button-spinner" aria-hidden="true" />
                    <span>Analyzing…</span>
                  </>
                ) : (
                  <>
                    <span>Analyze request</span>
                    <span aria-hidden="true">↗</span>
                  </>
                )}
              </Button>
            </div>
            {hasSavedDraft && onClearSavedDraft && (
              <p className="request-actions-hint">
                Clear input empties only the text box; Clear saved draft removes saved results and edits.
              </p>
            )}
          </div>
        </div>
        {error && (
          <NoticeBanner
            tone="error"
            role="alert"
            className="request-validation-banner"
            actions={request.trim() ? (
              <Button type="button" variant="danger" size="sm" onClick={onAnalyze} disabled={isAnalyzing}>
                Retry analysis
              </Button>
            ) : null}
          >
            <span id="request-error" className="validation-inline-copy">
              <span className="validation-badge-icon" aria-hidden="true">!</span>
              <span>{error}</span>
            </span>
          </NoticeBanner>
        )}
      </form>
      <div className="domain-note">
        <span className="domain-note-label">SUPPORTED DOMAINS</span>
        <span>Web Development</span>
        <i aria-hidden="true" />
        <span>Mobile Applications</span>
        <i aria-hidden="true" />
        <span>AI/Data Science</span>
      </div>
    </section>
  )
}

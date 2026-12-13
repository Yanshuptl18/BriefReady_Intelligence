import Badge from '../common/Badge.jsx'
import Button from '../common/Button.jsx'

export default function HeroSection({ onStart, hasResults = false }) {
  return (
    <section className="hero-section page-width" id="home">
      <div className="hero-copy">
        <p className="eyebrow"><span className="eyebrow-rule" /> PROJECT SCOPING, WITH CLARITY</p>
        <h1>Turn unclear client requests into <span>clear project briefs.</span></h1>
        <p className="hero-lede">
          Separate confirmed scope from vague or missing details before development starts—with source-linked evidence and ready-to-ask client questions.
        </p>
        <div className="hero-actions">
          <Button onClick={onStart}>
            Start analysis <span aria-hidden="true">↗</span>
          </Button>
          {hasResults ? (
            <a className="text-action" href="#analysis-results">
              Jump to analysis results <span aria-hidden="true">↓</span>
            </a>
          ) : (
            <a className="text-action" href="#how-it-works">
              See how it works <span aria-hidden="true">↓</span>
            </a>
          )}
        </div>
        <p className="hero-tagline">
          <span className="tagline-dot" aria-hidden="true" />
          <span>Clarity before commitment. Evidence before assumptions.</span>
        </p>
      </div>
      <div className="hero-visual" aria-label="A preview of evidence-based requirement review">
        <div className="preview-card">
          <div className="preview-top">
            <span className="preview-label">REQUIREMENT REVIEW</span>
            <span className="preview-count">01 / 07</span>
          </div>
          <p className="preview-requirement">Customer product browsing</p>
          <p className="preview-description">Customers should be able to browse products.</p>
          <div className="preview-status-row">
            <Badge tone="confirmed">Confirmed</Badge>
            <Badge tone="supported">Supported</Badge>
          </div>
          <div className="preview-evidence">
            <span className="quote-mark" aria-hidden="true">“</span>
            <span>Customers should be able to browse products</span>
          </div>
          <div className="preview-divider" />
          <div className="preview-question">
            <span className="question-mark" aria-hidden="true">?</span>
            <span>
              <b>One open decision</b>
              <small>Which payment provider should be used?</small>
            </span>
            <Badge tone="blocking" className="preview-priority">Blocking</Badge>
          </div>
        </div>
        <div className="visual-caption">
          <span className="caption-mark" aria-hidden="true">✓</span>
          <span>Evidence stays linked to every requirement and question.</span>
        </div>
      </div>
    </section>
  )
}

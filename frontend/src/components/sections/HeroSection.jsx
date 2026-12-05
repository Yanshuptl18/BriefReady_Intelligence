import Button from '../common/Button.jsx'

export default function HeroSection({ onStart }) {
  return (
    <section className="hero-section page-width" id="home">
      <div className="hero-copy">
        <p className="eyebrow"><span className="eyebrow-rule" /> PROJECT SCOPING, WITH CLARITY</p>
        <h1>Turn unclear client requests into <span>clear project briefs.</span></h1>
        <p className="hero-lede">Understand what your client actually needs before development begins. Identify confirmed requirements, unclear details, missing information, and the questions you should ask.</p>
        <div className="hero-actions"><Button onClick={onStart}>Start analysis <span aria-hidden="true">↗</span></Button><a className="text-action" href="#how-it-works">See how it works <span aria-hidden="true">↓</span></a></div>
        <p className="hero-tagline"><span className="tagline-dot" /> Clarity before commitment. Evidence before assumptions.</p>
      </div>
      <div className="hero-visual" aria-label="A preview of evidence-based requirement review">
        <div className="visual-orbit orbit-one" /><div className="visual-orbit orbit-two" />
        <div className="preview-card">
          <div className="preview-top"><span className="preview-label">REQUIREMENT REVIEW</span><span className="preview-count">01 / 07</span></div>
          <p className="preview-requirement">Customer product browsing</p>
          <p className="preview-description">Customers should be able to browse products.</p>
          <div className="preview-status-row"><span className="mini-status status-confirmed">Confirmed</span><span className="mini-status outcome-supported">Supported</span></div>
          <div className="preview-evidence"><span className="quote-mark">“</span><span>Customers should be able to browse products</span></div>
          <div className="preview-divider" />
          <div className="preview-question"><span className="question-mark">?</span><span><b>One open decision</b><small>Which payment provider should be used?</small></span><span className="mini-priority">BLOCKING</span></div>
        </div>
        <div className="visual-caption"><span className="caption-mark">✳</span><span>Evidence stays close to every decision.</span></div>
      </div>
    </section>
  )
}

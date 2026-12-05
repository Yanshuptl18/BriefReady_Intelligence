import HealthStatus from './components/HealthStatus.jsx'

const domains = ['Web development', 'Mobile applications', 'AI & data science']

function Mark() {
  return <span className="brand-mark" aria-hidden="true"><span /><span /><span /></span>
}

export default function App() {
  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="#top" aria-label="BriefReady Intelligence home">
          <Mark />
          <span>BriefReady<span className="brand-light"> Intelligence</span></span>
        </a>
        <div className="topbar-right">
          <HealthStatus />
          <span className="phase-label">FOUNDATION · PHASE 1</span>
        </div>
      </header>

      <section className="hero" id="top">
        <div className="hero-copy">
          <p className="eyebrow"><span className="eyebrow-line" /> PROJECT SCOPING, WITH CLARITY</p>
          <h1>Good projects<br />start with <span>good questions.</span></h1>
          <p className="tagline">Clarity before commitment. Evidence before assumptions.</p>
          <p className="hero-description">
            Turn an informal client request into a brief your whole team can stand behind.
            Start with what was actually said; keep open decisions visible.
          </p>
        </div>

        <div className="principle-card">
          <div className="principle-icon" aria-hidden="true">✳</div>
          <p className="principle-kicker">THE BRIEFREADY PROMISE</p>
          <p className="principle-quote">“If the client didn’t say it, we won’t call it confirmed.”</p>
          <div className="principle-rule" />
          <div className="principle-foot"><span>Human review stays in control</span><span className="arrow">↗</span></div>
        </div>
      </section>

      <section className="workspace" aria-labelledby="workspace-heading">
        <div className="section-heading">
          <div>
            <p className="eyebrow small-eyebrow">YOUR NEXT PROJECT</p>
            <h2 id="workspace-heading">A clearer brief starts here.</h2>
          </div>
          <span className="draft-label"><span /> NEW DRAFT</span>
        </div>

        <div className="intake-card">
          <label className="field-label" htmlFor="request">What did your client ask for?</label>
          <p className="field-hint">Paste the original message so every detail can be checked against its source.</p>
          <textarea id="request" placeholder={'For example: “I need a modern website for my business, mobile-friendly and ready as soon as possible…”'} disabled aria-describedby="intake-note" />
          <div className="intake-bottom">
            <span className="character-note">Your request will stay visible for evidence review.</span>
            <button className="primary-button" type="button" disabled>Analysis available in Phase 2 <span aria-hidden="true">↗</span></button>
          </div>
          <p className="phase-note" id="intake-note">Request analysis is not connected yet. This foundation does not generate or simulate AI results.</p>
        </div>

        <div className="domain-row">
          <span className="domain-label">BUILT FOR</span>
          {domains.map((domain, index) => <span className="domain-chip" key={domain}><span className="domain-index">0{index + 1}</span>{domain}</span>)}
        </div>
      </section>

      <footer className="footer">
        <span><Mark /> Evidence first. Clarity always.</span>
        <span>BriefReady Intelligence <span className="footer-divider">/</span> Round 2 build</span>
      </footer>
    </main>
  )
}

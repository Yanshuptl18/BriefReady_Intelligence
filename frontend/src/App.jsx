import { useCallback, useRef, useState } from 'react'
import Navbar from './components/layout/Navbar.jsx'
import Footer from './components/layout/Footer.jsx'
import HeroSection from './components/sections/HeroSection.jsx'
import RequestInput from './components/sections/RequestInput.jsx'
import AnalysisWorkspace from './components/sections/AnalysisWorkspace.jsx'
import EmptyState from './components/common/EmptyState.jsx'
import { useDemoAnalysis } from './hooks/useDemoAnalysis.js'

export default function App() {
  const { request, setRequest, domain, setDomain, isAnalyzing, analysis, error, runAnalysis, reset, loadExample } = useDemoAnalysis()
  const [menuOpen, setMenuOpen] = useState(false)
  const analysisRef = useRef(null)

  const focusRequest = useCallback(() => {
    setMenuOpen(false)
    document.getElementById('request-input')?.focus({ preventScroll: true })
    document.getElementById('workspace')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [])

  async function handleAnalyze() {
    const didAnalyze = await runAnalysis()
    if (didAnalyze) window.requestAnimationFrame(() => analysisRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }))
  }

  function handleReset() {
    reset()
    window.requestAnimationFrame(focusRequest)
  }

  return (
    <>
      <Navbar menuOpen={menuOpen} onMenuToggle={() => setMenuOpen((open) => !open)} onMenuClose={() => setMenuOpen(false)} onStart={focusRequest} />
      <main>
        <HeroSection onStart={focusRequest} />
        <RequestInput request={request} onRequestChange={setRequest} domain={domain} onDomainChange={setDomain} isAnalyzing={isAnalyzing} error={error} onAnalyze={handleAnalyze} onClear={handleReset} onLoadExample={loadExample} />
        {analysis ? <AnalysisWorkspace ref={analysisRef} analysis={analysis} onStartNew={handleReset} /> : isAnalyzing ? (
          <section className="loading-section" aria-live="polite" role="status">
            <span className="loading-spinner" aria-hidden="true" />
            <div><strong>Preparing the demonstration preview</strong><p>Sample data is being loaded. Your request is not being analyzed.</p></div>
          </section>
        ) : <div className="empty-results page-width"><EmptyState title="Your review starts with the source" text="Paste a request or load the synthetic example. The demo preview will show how evidence and open decisions can be reviewed." /></div>}
        <section className="how-section page-width" id="how-it-works" aria-labelledby="how-heading">
          <div className="section-intro"><p className="eyebrow">A CLEARER START</p><h2 id="how-heading">From first message to first conversation.</h2><p>BriefReady is designed to make open decisions visible before they turn into project assumptions.</p></div>
          <div className="how-grid">
            <HowStep number="01" title="Bring the request" text="Paste the client’s original words and keep the source in view." />
            <HowStep number="02" title="Set the context" text="Choose Web Development, Mobile Applications, or AI/Data Science." />
            <HowStep number="03" title="Review the evidence" text="Separate what is stated from what is still unclear or missing." />
            <HowStep number="04" title="Refine the brief" text="Review questions, track deliverables, edit, and copy a draft." />
          </div>
        </section>
      </main>
      <Footer />
    </>
  )
}

function HowStep({ number, title, text }) {
  return <article className="how-step"><span className="step-number">{number}</span><h3>{title}</h3><p>{text}</p></article>
}

import { useCallback, useRef, useState } from 'react'
import Navbar from './components/layout/Navbar.jsx'
import Footer from './components/layout/Footer.jsx'
import HeroSection from './components/sections/HeroSection.jsx'
import RequestInput from './components/sections/RequestInput.jsx'
import AnalysisWorkspace from './components/sections/AnalysisWorkspace.jsx'
import EmptyState from './components/common/EmptyState.jsx'
import SectionHeader from './components/common/SectionHeader.jsx'
import { useAnalysis } from './hooks/useAnalysis.js'

export default function App() {
  const {
    request, setRequest, domain, setDomain, isAnalyzing, analysis, sourceRequest, error,
    runAnalysis, reset, loadExample, loadDemoPreview, exitDemoPreview, hasSnapshotBehindPreview, isPreviewSession,
    workspaceDraft, setWorkspaceDraft, hasSavedDraft, clearSavedDraft, draftNotice, dismissDraftNotice,
  } = useAnalysis()
  const [menuOpen, setMenuOpen] = useState(false)
  const [hasLocalBriefChanges, setHasLocalBriefChanges] = useState(false)
  const analysisRef = useRef(null)

  const focusRequest = useCallback(() => {
    setMenuOpen(false)
    document.getElementById('request-input')?.focus({ preventScroll: true })
    document.getElementById('workspace')?.scrollIntoView?.({ behavior: 'smooth', block: 'start' })
  }, [])

  async function handleAnalyze() {
    const didAnalyze = await runAnalysis()
    if (didAnalyze) window.requestAnimationFrame(() => analysisRef.current?.scrollIntoView?.({ behavior: 'smooth', block: 'start' }))
  }

  function handlePreviewDemo() {
    setHasLocalBriefChanges(false)
    loadDemoPreview()
    window.requestAnimationFrame(() => analysisRef.current?.scrollIntoView?.({ behavior: 'smooth', block: 'start' }))
  }

  function handleExitPreview() {
    setHasLocalBriefChanges(false)
    exitDemoPreview()
    window.requestAnimationFrame(focusRequest)
  }

  function handleReset() {
    if (hasLocalBriefChanges && !window.confirm('Discard your local brief edits and start a new analysis?')) return
    setHasLocalBriefChanges(false)
    reset()
    window.requestAnimationFrame(focusRequest)
  }

  function handleClearSavedDraft() {
    if (
      (hasLocalBriefChanges || hasSavedDraft || (analysis && !isPreviewSession) || Object.keys(workspaceDraft.requirementReviews || {}).length)
      && !window.confirm('Clear your saved browser draft, requirement reviews, and brief edits?')
    ) {
      return
    }
    setHasLocalBriefChanges(false)
    clearSavedDraft()
    window.requestAnimationFrame(focusRequest)
  }

  return (
    <>
      <Navbar
        menuOpen={menuOpen}
        onMenuToggle={() => setMenuOpen((open) => !open)}
        onMenuClose={() => setMenuOpen(false)}
        onStart={focusRequest}
        executionMode={analysis?.execution_mode}
        hasResults={Boolean(analysis)}
      />
      <main>
        <HeroSection onStart={focusRequest} hasResults={Boolean(analysis)} />
        <RequestInput
          request={request}
          onRequestChange={setRequest}
          domain={domain}
          onDomainChange={setDomain}
          isAnalyzing={isAnalyzing}
          error={error}
          onAnalyze={handleAnalyze}
          onClear={() => setRequest('')}
          onLoadExample={loadExample}
          onPreviewDemo={handlePreviewDemo}
          hasSavedDraft={hasSavedDraft}
          onClearSavedDraft={handleClearSavedDraft}
          draftNotice={draftNotice}
          onDismissDraftNotice={dismissDraftNotice}
        />
        {analysis ? (
          <AnalysisWorkspace
            key={`${analysis.analysis_id}-${isPreviewSession ? 'preview' : 'real'}-${analysis.domain || ''}`}
            ref={analysisRef}
            analysis={analysis}
            sourceRequest={sourceRequest}
            initialDraftState={workspaceDraft}
            onDraftStateChange={setWorkspaceDraft}
            onStartNew={handleReset}
            isPreviewSession={isPreviewSession}
            onExitPreview={isPreviewSession ? handleExitPreview : undefined}
            hasRealDraftBehindPreview={hasSnapshotBehindPreview}
            onClearSavedDraft={handleClearSavedDraft}
            onRetryAnalysis={handleAnalyze}
            isRetrying={isAnalyzing}
            retryError={error}
            onBriefDirtyChange={setHasLocalBriefChanges}
          />
        ) : isAnalyzing ? (
          <section className="loading-section" aria-live="polite" role="status">
            <div className="loading-header">
              <span className="loading-spinner" aria-hidden="true" />
              <div><strong>Analyzing the request</strong><p>Connecting to the BriefReady backend. A hosted service may take a moment to wake.</p></div>
            </div>
            <div className="loading-skeleton" aria-hidden="true">
              <span className="skeleton-line skeleton-wide" />
              <span className="skeleton-line skeleton-medium" />
              <span className="skeleton-line skeleton-short" />
            </div>
          </section>
        ) : <div className="empty-results page-width"><EmptyState title="Your review starts with the source" text="Paste a client request, choose its domain, and submit it to the BriefReady backend. Gemini is optional; local fallback keeps the core workflow available." /></div>}
        <section className="how-section page-width" id="how-it-works" aria-labelledby="how-heading">
          <SectionHeader
            eyebrow="A CLEARER START"
            title="From first message to first conversation."
            titleId="how-heading"
            subtitle="BriefReady is designed to make open decisions visible before they turn into project assumptions."
            className="section-intro"
          />
          <div className="how-grid">
            <HowStep number="01" title="Bring the request" text="Paste the client’s original words and keep the source in view." />
            <HowStep number="02" title="Set the context" text="Choose Web Development, Mobile Applications, or AI/Data Science." />
            <HowStep number="03" title="Review the evidence" text="Separate what is stated from what is still unclear or missing." />
            <HowStep number="04" title="Refine the brief" text="Review questions, track deliverables, edit, copy, and download a PDF." />
          </div>
        </section>
      </main>
      <Footer hasResults={Boolean(analysis)} />
    </>
  )
}

function HowStep({ number, title, text }) {
  return <article className="how-step"><span className="step-number">{number}</span><h3>{title}</h3><p>{text}</p></article>
}

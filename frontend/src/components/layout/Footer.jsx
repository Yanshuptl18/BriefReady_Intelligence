export default function Footer({ hasResults = false }) {
  return (
    <footer className="site-footer page-width">
      <a href="#home" className="footer-brand">
        <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
        <span>BriefReady Intelligence</span>
      </a>
      <p>Clarity before commitment. Evidence before assumptions.</p>
      <div className="footer-links">
        {hasResults && <a href="#analysis-results" className="footer-link">Jump to results ↓</a>}
        <a href="#workspace" className="footer-link">Back to workspace ↑</a>
      </div>
    </footer>
  )
}

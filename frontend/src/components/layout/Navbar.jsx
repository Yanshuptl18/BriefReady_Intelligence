import HealthStatus from '../HealthStatus.jsx'
import Button from '../common/Button.jsx'

const modeLabels = { ai: 'AI-assisted', fallback: 'Local fallback', demo: 'Demo data' }

export default function Navbar({ menuOpen, onMenuToggle, onMenuClose, onStart, executionMode }) {
  return (
    <header className="site-header">
      <div className="nav-wrap page-width">
        <a href="#home" className="brand" aria-label="BriefReady Intelligence home">
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
          <span>BriefReady <span className="brand-muted">Intelligence</span></span>
        </a>
        <nav className={`nav-links ${menuOpen ? 'nav-links-open' : ''}`} aria-label="Main navigation" id="primary-navigation">
          <a href="#home" onClick={onMenuClose}>Home</a>
          <a href="#workspace" onClick={onMenuClose}>Workspace</a>
          <a href="#how-it-works" onClick={onMenuClose}>How it works</a>
          <Button className="nav-mobile-cta" onClick={onStart}>Start analysis <span aria-hidden="true">↗</span></Button>
        </nav>
        <div className="nav-actions">
          <span className="nav-health" title="Health endpoint reports backend availability; analysis mode is shown separately"><HealthStatus /></span>
          <span className={`demo-pill mode-pill mode-${executionMode || 'ready'}`}>{modeLabels[executionMode] || 'Backend analysis'}</span>
          <Button className="nav-cta" onClick={onStart}>Start analysis <span aria-hidden="true">↗</span></Button>
        </div>
        <button className="menu-toggle" type="button" aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'} aria-expanded={menuOpen} aria-controls="primary-navigation" onClick={onMenuToggle}>
          <span /><span /><span />
        </button>
      </div>
    </header>
  )
}

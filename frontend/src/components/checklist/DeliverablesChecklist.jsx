export default function DeliverablesChecklist({ items, completed, onChange }) {
  const progress = items.length ? Math.round((completed.length / items.length) * 100) : 0

  function toggleItem(id) {
    onChange((current) => current.includes(id) ? current.filter((item) => item !== id) : [...current, id])
  }

  return (
    <section className="panel checklist-panel" aria-labelledby="checklist-title">
      <div className="panel-heading"><div><p className="eyebrow">SCOPE SNAPSHOT</p><h3 id="checklist-title">Deliverables checklist</h3></div><span className="panel-count">{completed.length}<span> / {items.length}</span></span></div>
      <p className="panel-description">Check off items as you review them. This progress is only held in this page.</p>
      <div className="progress-track" role="progressbar" aria-label="Deliverables reviewed" aria-valuemin="0" aria-valuemax={items.length} aria-valuenow={completed.length}><span style={{ width: `${progress}%` }} /></div>
      <ul className="checklist">{items.map((item) => <li key={item.id}><label className={`checklist-item ${completed.includes(item.id) ? 'checklist-done' : ''}`}><input type="checkbox" checked={completed.includes(item.id)} onChange={() => toggleItem(item.id)} /><span className="custom-check" aria-hidden="true">✓</span><span>{item.label}</span></label></li>)}</ul>
      <p className="progress-caption">{completed.length} of {items.length} deliverables reviewed · {progress}%</p>
    </section>
  )
}

import Badge from '../common/Badge.jsx'

export default function DeliverablesChecklist({ items, completed, onChange, requirements = [] }) {
  const requirementTitles = new Map(requirements.map((item) => [item.id, item.title]))
  const completeCount = items.filter((item) => completed.has(item.id)).length
  const progress = items.length ? Math.round((completeCount / items.length) * 100) : 0
  function toggleItem(id) {
    onChange((current) => {
      const next = new Set(current)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  return (
    <section className="panel checklist-panel" aria-labelledby="checklist-title">
      <div className="panel-heading"><div><p className="eyebrow">SCOPE SNAPSHOT</p><h3 id="checklist-title">Deliverables checklist</h3></div><span className="panel-count">{completeCount}<span> / {items.length}</span></span></div>
      <p className="panel-description">Check off work as you review it. Progress is held only in this page.</p>
      <div className="progress-track" role="progressbar" aria-label="Deliverables completed" aria-valuemin="0" aria-valuemax={items.length || 1} aria-valuenow={completeCount}><span style={{ width: `${progress}%` }} /></div>
      {items.length ? <ul className="checklist">{items.map((item) => <li key={item.id}><label className={`checklist-item ${completed.has(item.id) ? 'checklist-done' : ''}`}><input type="checkbox" checked={completed.has(item.id)} onChange={() => toggleItem(item.id)} /><span className="custom-check" aria-hidden="true">✓</span><span className="deliverable-copy"><span className="deliverable-title">{item.title}</span>{item.description && <small>{item.description}</small>}{item.related_requirement_ids?.length > 0 && <small>Related: {item.related_requirement_ids.map((id) => requirementTitles.get(id) || id).join(', ')}</small>}<span className="deliverable-badges">{item.needs_confirmation && <Badge tone="review">Client confirmation</Badge>}{item.priority && <Badge tone={item.priority}>{item.priority}</Badge>}</span></span></label></li>)}</ul> : <p className="panel-empty">No deliverables were returned for this request.</p>}
      <p className="progress-caption">{completeCount} of {items.length} deliverables completed · {progress}%</p>
    </section>
  )
}

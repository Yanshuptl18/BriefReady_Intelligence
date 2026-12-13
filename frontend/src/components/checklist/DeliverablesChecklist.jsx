import Badge from '../common/Badge.jsx'
import EmptyState from '../common/EmptyState.jsx'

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
      <div className="panel-heading">
        <div>
          <p className="eyebrow">SCOPE SNAPSHOT</p>
          <h3 id="checklist-title">Deliverables checklist</h3>
        </div>
        <span className="panel-count" aria-label={`${items.length} deliverables`}>{items.length}</span>
      </div>
      <p className="panel-description">Check off deliverables as you review scope. Progress saves locally in this browser draft.</p>
      <div
        className="progress-track"
        role="progressbar"
        aria-label="Deliverables completed"
        aria-valuemin="0"
        aria-valuemax={items.length || 1}
        aria-valuenow={completeCount}
      >
        <span style={{ width: `${progress}%` }} />
      </div>
      {items.length ? (
        <ul className="checklist">
          {items.map((item) => {
            const isChecked = completed.has(item.id)
            return (
              <li key={item.id}>
                <label className={`checklist-item ${isChecked ? 'checklist-done' : ''}`.trim()}>
                  <input type="checkbox" checked={isChecked} onChange={() => toggleItem(item.id)} />
                  <span className="custom-check" aria-hidden="true">✓</span>
                  <span className="deliverable-copy">
                    <span className="deliverable-title">{item.title}</span>
                    {item.description && <small>{item.description}</small>}
                    {item.related_requirement_ids?.length > 0 && (
                      <small className="related-reference">
                        Related: {item.related_requirement_ids.map((id) => requirementTitles.get(id) || id).join(', ')}
                      </small>
                    )}
                    {(item.needs_confirmation || item.priority) && (
                      <span className="deliverable-badges">
                        {item.needs_confirmation && <Badge tone="review">Client confirmation</Badge>}
                        {item.priority && <Badge tone={item.priority}>{item.priority}</Badge>}
                      </span>
                    )}
                  </span>
                </label>
              </li>
            )
          })}
        </ul>
      ) : (
        <EmptyState
          headingLevel={4}
          className="panel-empty-state"
          title="No deliverables extracted"
          text="No deliverable milestones were returned for this client request."
        />
      )}
      <p className="progress-caption">{completeCount} of {items.length} deliverables completed · {progress}%</p>
    </section>
  )
}

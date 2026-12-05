import { useMemo, useState } from 'react'
import RequirementCard from './RequirementCard.jsx'
import RequirementFilters from './RequirementFilters.jsx'
import EmptyState from '../common/EmptyState.jsx'

export default function RequirementList({ requirements }) {
  const [activeFilter, setActiveFilter] = useState('All')
  const counts = useMemo(() => requirements.reduce((total, item) => ({ ...total, [item.status]: total[item.status] + 1, All: total.All + 1 }), { All: 0, Confirmed: 0, Unclear: 0, Missing: 0 }), [requirements])
  const visibleRequirements = activeFilter === 'All' ? requirements : requirements.filter((item) => item.status === activeFilter)

  return (
    <section className="requirements-section" aria-labelledby="requirements-title">
      <div className="section-title-row"><div><p className="eyebrow">EVIDENCE REVIEW</p><h3 id="requirements-title">Requirements</h3><p>Requirement status and evidence verification are shown separately.</p></div><RequirementFilters active={activeFilter} onChange={setActiveFilter} counts={counts} /></div>
      {visibleRequirements.length ? <div className="requirement-list">{visibleRequirements.map((item) => <RequirementCard key={item.id} requirement={item} />)}</div> : <EmptyState title="No requirements in this filter" text="Choose another status to review the sample requirements." />}
    </section>
  )
}

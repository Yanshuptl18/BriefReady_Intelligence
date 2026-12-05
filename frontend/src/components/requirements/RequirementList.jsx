import { useMemo, useState } from 'react'
import RequirementCard from './RequirementCard.jsx'
import RequirementFilters from './RequirementFilters.jsx'
import EmptyState from '../common/EmptyState.jsx'

export default function RequirementList({ requirements }) {
  const [activeFilter, setActiveFilter] = useState('all')
  const counts = useMemo(() => requirements.reduce((total, item) => {
    total.all += 1
    if (Object.hasOwn(total, item.status)) total[item.status] += 1
    return total
  }, { all: 0, confirmed: 0, unclear: 0, missing: 0 }), [requirements])
  const visibleRequirements = activeFilter === 'all' ? requirements : requirements.filter((item) => item.status === activeFilter)

  return (
    <section className="requirements-section" aria-labelledby="requirements-title">
      <div className="section-title-row"><div><p className="eyebrow">EVIDENCE REVIEW</p><h3 id="requirements-title">Requirements</h3><p>Requirement status and evidence verification are shown separately.</p></div><RequirementFilters active={activeFilter} onChange={setActiveFilter} counts={counts} /></div>
      {visibleRequirements.length ? <div className="requirement-list">{visibleRequirements.map((item) => {
        const conflictGroup = item.id.replace(/-[12]$/, '')
        const conflictingQuotes = item.verification_outcome === 'contradicted'
          ? requirements.filter((candidate) => candidate.verification_outcome === 'contradicted' && candidate.id.replace(/-[12]$/, '') === conflictGroup).map((candidate) => candidate.evidence_quote)
          : []
        return <RequirementCard key={item.id} requirement={item} conflictingQuotes={conflictingQuotes} />
      })}</div> : <EmptyState title="No requirements in this filter" text="Choose another status or review all requirements." />}
    </section>
  )
}

import { useMemo, useState } from 'react'
import Badge from '../common/Badge.jsx'

const priorities = ['all', 'blocking', 'important', 'minor']
const priorityLabels = { blocking: 'Blocking', important: 'Important', minor: 'Minor' }

export default function ClarificationQuestions({ questions, requirements = [] }) {
  const [activePriority, setActivePriority] = useState('all')
  const requirementTitles = useMemo(() => new Map(requirements.map((item) => [item.id, item.title])), [requirements])
  const visibleQuestions = activePriority === 'all' ? questions : questions.filter((item) => item.priority === activePriority)
  return (
    <section className="panel questions-panel" aria-labelledby="questions-title">
      <div className="panel-heading"><div><p className="eyebrow">OPEN DECISIONS</p><h3 id="questions-title">Questions to ask</h3></div><span className="panel-count">{questions.length}</span></div>
      <p className="panel-description">Prioritized questions linked to unresolved requirements.</p>
      {questions.length > 0 && <div className="priority-filters" role="group" aria-label="Filter questions by priority">{priorities.map((priority) => <button key={priority} type="button" aria-pressed={activePriority === priority} className={activePriority === priority ? 'priority-filter-active' : ''} onClick={() => setActivePriority(priority)}>{priority === 'all' ? 'All' : priorityLabels[priority]}</button>)}</div>}
      {visibleQuestions.length ? <ol className="question-list">{visibleQuestions.map((question, index) => <li className="question-item" key={question.id}><span className="question-index">{String(index + 1).padStart(2, '0')}</span><div className="question-content"><div className="question-top"><Badge tone={question.priority}>{priorityLabels[question.priority] || question.priority}</Badge>{question.needs_human_review && <Badge tone="review">Review</Badge>}</div><p>{question.question}</p>{question.reason && <small>{question.reason}</small>}{question.expected_clarification && <small className="expected-clarification">Expected clarification: {question.expected_clarification}</small>}{question.related_requirement_id && <small className="related-reference">Related requirement: {requirementTitles.get(question.related_requirement_id) || question.related_requirement_id}</small>}</div></li>)}</ol> : <p className="panel-empty">No clarification questions were returned for this priority.</p>}
    </section>
  )
}

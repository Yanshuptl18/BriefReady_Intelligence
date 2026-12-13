import { useMemo, useState } from 'react'
import Badge from '../common/Badge.jsx'
import Button from '../common/Button.jsx'
import EmptyState from '../common/EmptyState.jsx'
import SegmentedControl from '../common/SegmentedControl.jsx'

const priorities = ['all', 'blocking', 'important', 'minor']
const priorityLabels = { blocking: 'Blocking', important: 'Important', minor: 'Minor' }

function formatQuestionsForClipboard(questions, requirementTitles) {
  return questions
    .map((question, index) => {
      const priority = priorityLabels[question.priority] || question.priority || 'Open'
      const lines = [`${index + 1}. [${priority}] ${question.question}`]
      if (question.expected_clarification) {
        lines.push(`   Expected clarification: ${question.expected_clarification}`)
      }
      if (question.related_requirement_id) {
        const title = requirementTitles.get(question.related_requirement_id) || question.related_requirement_id
        lines.push(`   Related requirement: ${title}`)
      }
      return lines.join('\n')
    })
    .join('\n\n')
}

export default function ClarificationQuestions({ questions, requirements = [] }) {
  const [activePriority, setActivePriority] = useState('all')
  const [copyStatus, setCopyStatus] = useState('')
  const requirementTitles = useMemo(() => new Map(requirements.map((item) => [item.id, item.title])), [requirements])
  const priorityCounts = useMemo(() => questions.reduce((acc, item) => {
    acc.all += 1
    if (Object.hasOwn(acc, item.priority)) acc[item.priority] += 1
    return acc
  }, { all: 0, blocking: 0, important: 0, minor: 0 }), [questions])

  const visibleQuestions = activePriority === 'all'
    ? questions
    : questions.filter((item) => item.priority === activePriority)

  const filterItems = priorities.map((priority) => ({
    value: priority,
    label: priority === 'all' ? 'All' : priorityLabels[priority],
  }))

  async function copyQuestions() {
    if (!visibleQuestions.length) return
    const text = formatQuestionsForClipboard(visibleQuestions, requirementTitles)
    try {
      if (!navigator.clipboard?.writeText) throw new Error('clipboard unavailable')
      await navigator.clipboard.writeText(text)
      setCopyStatus(`Copied ${visibleQuestions.length} question${visibleQuestions.length > 1 ? 's' : ''} to clipboard.`)
    } catch {
      setCopyStatus('Clipboard access is blocked. Copy open questions from the editable brief below.')
    }
  }

  return (
    <section className="panel questions-panel" aria-labelledby="questions-title">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">OPEN DECISIONS</p>
          <h3 id="questions-title">Questions to ask</h3>
        </div>
        <div className="panel-heading-actions">
          {visibleQuestions.length > 0 && (
            <Button type="button" variant="quiet" size="sm" onClick={copyQuestions}>
              Copy questions
            </Button>
          )}
          <span className="panel-count" aria-label={`${questions.length} total questions`}>{questions.length}</span>
        </div>
      </div>
      <p className="panel-description">Prioritized questions linked to unclear, missing, or conflicting scope.</p>
      {copyStatus && <p className="panel-copy-status" role="status" aria-live="polite">{copyStatus}</p>}
      {questions.length > 0 && (
        <div className="priority-filters-wrap">
          <SegmentedControl
            label="Filter questions by priority"
            items={filterItems}
            activeValue={activePriority}
            activeButtonClass="priority-filter-active"
            onChange={(nextPriority) => {
              setActivePriority(nextPriority)
              setCopyStatus('')
            }}
          />
          <div className="priority-counts-summary" aria-label="Question counts by priority">
            <span>All: <strong>{priorityCounts.all}</strong></span>
            <span>Blocking: <strong>{priorityCounts.blocking}</strong></span>
            <span>Important: <strong>{priorityCounts.important}</strong></span>
            <span>Minor: <strong>{priorityCounts.minor}</strong></span>
          </div>
        </div>
      )}
      {visibleQuestions.length ? (
        <ol className="question-list">
          {visibleQuestions.map((question, index) => (
            <li
              className={`question-item ${question.priority === 'blocking' ? 'question-item-blocking' : ''}`.trim()}
              key={question.id}
            >
              <span className="question-index">{String(index + 1).padStart(2, '0')}</span>
              <div className="question-content">
                <div className="question-top">
                  <Badge tone={question.priority}>{priorityLabels[question.priority] || question.priority}</Badge>
                </div>
                <p>{question.question}</p>
                {question.reason && <small>{question.reason}</small>}
                {question.expected_clarification && (
                  <small className="expected-clarification">
                    Expected clarification: {question.expected_clarification}
                  </small>
                )}
                {question.related_requirement_id && (
                  <small className="related-reference">
                    Related requirement: {requirementTitles.get(question.related_requirement_id) || question.related_requirement_id}
                  </small>
                )}
              </div>
            </li>
          ))}
        </ol>
      ) : (
        <EmptyState
          headingLevel={4}
          className="panel-empty-state"
          title={questions.length ? 'No questions for this priority' : 'No open clarification questions'}
          text={questions.length
            ? 'Switch back to All or choose another priority filter to inspect open decisions.'
            : 'No unresolved scope gaps required follow-up questions for this analysis.'}
          actions={activePriority !== 'all' ? (
            <Button type="button" variant="quiet" size="sm" onClick={() => setActivePriority('all')}>
              Show all questions
            </Button>
          ) : null}
        />
      )}
    </section>
  )
}

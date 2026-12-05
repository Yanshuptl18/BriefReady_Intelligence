import Badge from '../common/Badge.jsx'

const priorityTone = { Blocking: 'blocking', Important: 'important', Minor: 'minor' }

export default function ClarificationQuestions({ questions }) {
  return (
    <section className="panel questions-panel" aria-labelledby="questions-title">
      <div className="panel-heading"><div><p className="eyebrow">OPEN DECISIONS</p><h3 id="questions-title">Questions to ask</h3></div><span className="panel-count">{questions.length}</span></div>
      <p className="panel-description">Prioritized questions linked to unresolved details in the sample.</p>
      <ol className="question-list">{questions.map((question, index) => <li className="question-item" key={question.id}><span className="question-index">0{index + 1}</span><div className="question-content"><div className="question-top"><Badge tone={priorityTone[question.priority]}>{question.priority}</Badge></div><p>{question.text}</p><small>{question.reason}</small></div></li>)}</ol>
    </section>
  )
}

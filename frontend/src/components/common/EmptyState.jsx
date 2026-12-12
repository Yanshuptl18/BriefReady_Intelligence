export default function EmptyState({ title, text, headingLevel = 3 }) {
  const Heading = headingLevel === 4 ? 'h4' : 'h3'
  return <div className="empty-state"><span className="empty-icon" aria-hidden="true">⌕</span><Heading className="empty-state-title">{title}</Heading><p>{text}</p></div>
}

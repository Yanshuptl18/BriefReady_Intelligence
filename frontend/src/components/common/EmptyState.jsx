export default function EmptyState({
  title,
  text,
  headingLevel = 3,
  actions = null,
  className = '',
}) {
  const Heading = headingLevel === 2 ? 'h2' : headingLevel === 4 ? 'h4' : 'h3'
  return (
    <div className={`empty-state ${className}`.trim()}>
      <span className="empty-icon" aria-hidden="true">⌕</span>
      <Heading className="empty-state-title">{title}</Heading>
      <p>{text}</p>
      {actions ? <div className="empty-state-actions">{actions}</div> : null}
    </div>
  )
}

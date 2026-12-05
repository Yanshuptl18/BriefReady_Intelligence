export default function EmptyState({ title, text }) {
  return <div className="empty-state"><span className="empty-icon" aria-hidden="true">⌕</span><h4>{title}</h4><p>{text}</p></div>
}

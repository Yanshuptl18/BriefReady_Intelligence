export default function NoticeBanner({
  tone = 'info',
  title = '',
  role = 'status',
  actions = null,
  children,
  className = '',
}) {
  return (
    <div
      className={`notice-banner notice-banner-${tone} ${className}`.trim()}
      role={role}
    >
      <div className="notice-banner-body">
        {title ? <strong className="notice-banner-title">{title}</strong> : null}
        <div>{children}</div>
      </div>
      {actions ? (
        <div className="notice-banner-actions">{actions}</div>
      ) : null}
    </div>
  )
}

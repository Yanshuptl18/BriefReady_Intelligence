export default function SectionHeader({
  eyebrow = '',
  title,
  titleId,
  headingLevel = 2,
  subtitle = '',
  actions = null,
  className = '',
}) {
  const Heading = headingLevel === 3 ? 'h3' : headingLevel === 4 ? 'h4' : 'h2'

  return (
    <div className={`section-header ${className}`.trim()}>
      <div className="section-header-copy">
        {eyebrow ? (
          <p className="eyebrow">
            <span className="eyebrow-rule" aria-hidden="true" />
            <span>{eyebrow}</span>
          </p>
        ) : null}
        <Heading id={titleId} className="section-header-title">
          {title}
        </Heading>
        {subtitle ? (
          <p className="section-header-subtitle">{subtitle}</p>
        ) : null}
      </div>
      {actions ? (
        <div className="section-header-actions">{actions}</div>
      ) : null}
    </div>
  )
}

export default function SegmentedControl({
  label,
  items = [],
  activeValue,
  onChange,
  activeButtonClass = '',
  className = '',
}) {
  return (
    <div
      className={`segmented-control ${className}`.trim()}
      role="group"
      aria-label={label}
    >
      {items.map((item) => {
        const isActive = item.value === activeValue
        return (
          <button
            key={item.value}
            type="button"
            className={`segmented-control-btn ${isActive ? `segmented-control-btn-active ${activeButtonClass}` : ''}`.trim()}
            aria-pressed={isActive}
            onClick={() => onChange(item.value)}
            disabled={item.disabled}
          >
            <span>{item.label}</span>
            {typeof item.count === 'number' ? (
              <span className="segmented-control-count">{item.count}</span>
            ) : null}
          </button>
        )
      })}
    </div>
  )
}

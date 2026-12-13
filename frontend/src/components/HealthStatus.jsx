import { useEffect, useState } from 'react'
import { getHealth } from '../services/api.js'

export default function HealthStatus() {
  const [status, setStatus] = useState('checking')

  useEffect(() => {
    let active = true
    getHealth()
      .then((health) => {
        if (active) setStatus(health.status === 'healthy' ? 'connected' : 'unavailable')
      })
      .catch(() => {
        if (active) setStatus('unavailable')
      })
    return () => { active = false }
  }, [])

  const statusCopy = {
    checking: { full: 'Checking backend', compact: 'Checking' },
    connected: { full: 'Backend connected', compact: 'Connected' },
    unavailable: { full: 'Backend unavailable', compact: 'Offline' },
  }[status]

  return (
    <span
      className={`health health-${status}`}
      role="status"
      aria-live="polite"
      aria-label={statusCopy.full}
      title={statusCopy.full}
    >
      <span className="health-dot" aria-hidden="true" />
      <span className="health-text-full">{statusCopy.full}</span>
      <span className="health-text-compact" aria-hidden="true">{statusCopy.compact}</span>
    </span>
  )
}
